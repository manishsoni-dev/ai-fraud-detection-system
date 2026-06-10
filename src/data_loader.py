"""Data loading utilities.

This module provides a small, focused data-loading layer used by the
training and evaluation code. Functions are intentionally minimal and
validate inputs early so later steps can assume a clean `X, y` pair.

Sampling strategies
-------------------
Two strategies are supported, controlled by ``SAMPLING_STRATEGY`` in
``src.config``:

``"fraud_aware"`` (default)
    Keeps every fraud row and samples a fixed number of legitimate rows
    (``LEGIT_SAMPLE_SIZE``). This produces a richer held-out test set
    because the proportional strategy at 100k rows yields only ~129 fraud
    examples from a 0.129%-fraud-rate dataset.

``"proportional"`` (legacy)
    Draws a stratified sample of ``TRAIN_SAMPLE_SIZE`` rows that mirrors
    the full dataset's class distribution. Use when exact class-ratio
    preservation is required (e.g., probability calibration studies).
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from .config import (
    DATA_CHUNK_SIZE,
    DROP_COLUMNS,
    DUPLICATE_ROW_POLICY,
    LEGIT_SAMPLE_SIZE,
    MAX_FRAUD_ROWS,
    MEMORY_EFFICIENT_FILE_SIZE_MB,
    OPTIMIZE_DTYPES,
    RANDOM_STATE,
    RAW_DATA_PATH,
    REQUIRED_COLUMNS,
    SAMPLING_STRATEGY,
    TARGET_COLUMN,
    TRAIN_SAMPLE_SIZE,
    USE_ALL_FRAUD_CASES,
    USE_MEMORY_EFFICIENT_LOADING,
)


# ---------------------------------------------------------------------------
# Schema validation helpers
# ---------------------------------------------------------------------------


def validate_dataset_schema(df: pd.DataFrame) -> None:
    """Validate dataset schema and target column values.

    This function focuses on schema and target integrity and does NOT perform
    duplicate-row policy checks; those are handled separately by
    `check_duplicate_rows` so callers can choose the appropriate policy.
    """
    if df is None:
        raise ValueError("No DataFrame provided for validation")
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pandas.DataFrame, got {type(df)}")

    if df.empty:
        raise ValueError("Loaded dataset is empty")

    # required columns must be present for raw data validation
    missing_required = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing_required:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing_required)}")

    if TARGET_COLUMN not in df.columns:
        raise ValueError(
            f"Target column '{TARGET_COLUMN}' not found in dataset columns: {list(df.columns)}"
        )

    # target values should be binary 0/1 and contain both classes
    target_series = df[TARGET_COLUMN]
    if target_series.isnull().any():
        raise ValueError(f"Target column '{TARGET_COLUMN}' contains missing values")

    coerced = pd.to_numeric(target_series, errors="coerce")
    if coerced.isna().any():
        raise ValueError(f"Target column '{TARGET_COLUMN}' contains non-numeric values")

    unique_vals = set(int(x) for x in coerced.unique())
    if not unique_vals.issubset({0, 1}):
        raise ValueError(
            f"Target column '{TARGET_COLUMN}' must contain only binary values 0 and 1; found: {sorted(unique_vals)}"
        )

    if len(unique_vals) < 2:
        raise ValueError(f"Target column '{TARGET_COLUMN}' must contain at least two classes (both 0 and 1)")


def check_duplicate_rows(df: pd.DataFrame, policy: str = DUPLICATE_ROW_POLICY) -> pd.DataFrame:
    """Handle duplicate rows according to `policy` and return the DataFrame.

    Policies:
    - "error": raise ValueError
    - "warn": print a warning and return df unchanged
    - "drop": drop exact duplicate rows and return cleaned df
    - "ignore": return df unchanged
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")

    if not isinstance(policy, str):
        raise ValueError("policy must be a string")

    dup_count = int(df.duplicated().sum())
    if dup_count == 0:
        return df

    policy = policy.lower()
    if policy == "error":
        raise ValueError(f"Dataset contains {dup_count} duplicated rows; remove duplicates before training")
    if policy == "warn":
        print(f"Warning: dataset contains {dup_count} duplicate-looking rows after column selection; training will continue.")
        return df
    if policy == "drop":
        new_df = df.drop_duplicates()
        dropped = dup_count - int(new_df.duplicated().sum())
        print(f"Dropped {dropped} duplicate rows per DUPLICATE_ROW_POLICY='drop'.")
        return new_df
    if policy == "ignore":
        return df
    raise ValueError(f"Invalid DUPLICATE_ROW_POLICY: {policy}")


# ---------------------------------------------------------------------------
# Feature / column helpers
# ---------------------------------------------------------------------------


def split_features_target(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """Split DataFrame into features `X` and target `y`.

    The function validates the input before splitting.
    """
    validate_dataset_schema(df)
    X = df.drop(columns=[TARGET_COLUMN])
    y = df[TARGET_COLUMN].copy()
    return X, y


def drop_unusable_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of ``df`` with high-cardinality identifier columns dropped.

    The function is defensive: it copies the input DataFrame and only drops
    columns that actually exist in the data. This prevents accidental
    KeyErrors when optional columns are not present.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")

    out = df.copy()
    to_drop = [c for c in DROP_COLUMNS if c in out.columns]
    if to_drop:
        out = out.drop(columns=to_drop)
    return out


def stratified_sample(
    df: pd.DataFrame, target_column: str, sample_size: Optional[int], random_state: int
) -> pd.DataFrame:
    """Return a stratified sample of ``df`` preserving target distribution.

    Behavior:
    - If ``sample_size`` is ``None`` -> return ``df`` unchanged.
    - If ``sample_size`` >= ``len(df)`` -> return ``df`` unchanged.
    - Otherwise use ``train_test_split`` with ``stratify=df[target_column]`` to
      draw ``sample_size`` rows without breaking class balance.
    """
    if sample_size is None:
        return df

    n = len(df)
    if sample_size >= n:
        return df

    train_df, _ = train_test_split(
        df, train_size=sample_size, stratify=df[target_column], random_state=random_state, shuffle=True
    )
    return train_df


def optimize_dtypes(df: pd.DataFrame) -> pd.DataFrame:
    """Return a DataFrame with memory-optimized dtypes.

    - downcast integer and float columns where safe
    - convert low-cardinality object columns (e.g., `type`) to category
    - skip high-cardinality identifier columns defined in `DROP_COLUMNS`
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")

    out = df.copy()

    # downcast integers
    int_cols = out.select_dtypes(include=["int64", "int32", "int"]).columns.tolist()
    for col in int_cols:
        out[col] = pd.to_numeric(out[col], downcast="integer")

    # downcast floats
    float_cols = out.select_dtypes(include=["float64", "float"]).columns.tolist()
    for col in float_cols:
        out[col] = pd.to_numeric(out[col], downcast="float")

    # convert low-cardinality object columns to category, but skip DROP_COLUMNS
    obj_cols = out.select_dtypes(include=["object"]).columns.tolist()
    n_rows = len(out)
    for col in obj_cols:
        if col in DROP_COLUMNS:
            continue
        nunique = out[col].nunique(dropna=False)
        if n_rows == 0:
            continue
        if (nunique / n_rows) <= 0.05 or nunique <= 20 or col == "type":
            out[col] = out[col].astype("category")

    return out


def get_training_columns() -> List[str]:
    """Return a list of CSV columns to load for training.

    The list includes required columns and useful optional columns while
    excluding high-cardinality identifiers in `DROP_COLUMNS` to avoid
    unnecessary memory usage.
    """
    useful_optional = ["step", "type", "isFlaggedFraud"]

    cols = list(REQUIRED_COLUMNS)
    for col in useful_optional:
        if col not in cols:
            cols.append(col)

    if TARGET_COLUMN not in cols:
        cols.append(TARGET_COLUMN)

    cols = [c for c in cols if c not in DROP_COLUMNS]
    return cols


def should_use_memory_efficient_loading(path: Path) -> bool:
    """Decide whether to use chunked, memory-efficient CSV loading.

    Returns True if the feature is enabled and the file size exceeds the
    configured `MEMORY_EFFICIENT_FILE_SIZE_MB` threshold.
    """
    if not USE_MEMORY_EFFICIENT_LOADING:
        return False
    try:
        size_mb = path.stat().st_size / (1024 * 1024)
    except Exception:
        return True
    return size_mb > MEMORY_EFFICIENT_FILE_SIZE_MB


# ---------------------------------------------------------------------------
# Full CSV loader (legacy path, used by load_data)
# ---------------------------------------------------------------------------


def load_data(path: Union[str, Path] = RAW_DATA_PATH) -> Tuple[pd.DataFrame, pd.Series]:
    """Load a CSV dataset, validate it, and split into features and target.

    Parameters
    ----------
    path:
        Path to the CSV file. Defaults to the `RAW_DATA_PATH` from config.

    Returns
    -------
    Tuple[pd.DataFrame, pd.Series]
        Features `X` and target `y`.

    Raises
    ------
    FileNotFoundError
        If the CSV file does not exist at `path`.
    ValueError
        If the loaded DataFrame is empty or missing the target column.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Data file not found at: {p}")

    df = pd.read_csv(p)
    df = validate_dataset(df)
    X, y = split_features_target(df)
    return X, y


def validate_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Validate schema and apply duplicate-row policy; return (possibly cleaned) df."""
    validate_dataset_schema(df)
    df = check_duplicate_rows(df, DUPLICATE_ROW_POLICY)
    return df


# ---------------------------------------------------------------------------
# Fraud-aware sampler
# ---------------------------------------------------------------------------


def fraud_aware_sample_from_csv(
    path: Union[str, Path] = RAW_DATA_PATH,
    legit_sample_size: int = LEGIT_SAMPLE_SIZE,
    use_all_fraud_cases: bool = USE_ALL_FRAUD_CASES,
    max_fraud_rows: Optional[int] = MAX_FRAUD_ROWS,
    random_state: int = RANDOM_STATE,
) -> pd.DataFrame:
    """Load a fraud-aware sample from the raw CSV using chunked reading.

    Strategy
    --------
    Pass 1 – count fraud vs. legitimate rows in the file.
    Pass 2 – collect all (or up to ``max_fraud_rows``) fraud rows and
              sample ``legit_sample_size`` legitimate rows deterministically.

    The legitimate sampling uses a per-chunk probability so that, on
    average, exactly ``legit_sample_size`` rows are retained. Due to chunk
    granularity the actual count may differ by a small amount; a final
    trim is applied if the dataset overshoots.

    Parameters
    ----------
    path : str or Path
        Path to the raw CSV file.
    legit_sample_size : int
        Target number of legitimate (non-fraud) rows to include.
    use_all_fraud_cases : bool
        If True, include every fraud row from the file.
        If False, apply ``max_fraud_rows`` as a cap.
    max_fraud_rows : int or None
        Maximum fraud rows to keep when ``use_all_fraud_cases`` is False.
        Ignored when ``use_all_fraud_cases`` is True.
    random_state : int
        Seed for deterministic sampling.

    Returns
    -------
    pd.DataFrame
        Shuffled DataFrame containing both fraud and legitimate rows,
        with all training columns and the target column.

    Raises
    ------
    FileNotFoundError
        If the CSV does not exist at *path*.
    ValueError
        If required columns are missing or the dataset is empty.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Data file not found at: {p}")

    usecols = get_training_columns()

    # Validate that required columns exist in the file header
    cols_in_file = pd.read_csv(p, nrows=0).columns.tolist()
    missing_required = set(REQUIRED_COLUMNS) - set(cols_in_file)
    if missing_required:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing_required)}")

    # Restrict usecols to what actually exists in the file
    usecols = [c for c in usecols if c in cols_in_file]

    # ------------------------------------------------------------------
    # Pass 1: count fraud and legitimate rows
    # ------------------------------------------------------------------
    total_fraud: int = 0
    total_legit: int = 0

    for chunk in pd.read_csv(p, usecols=usecols, chunksize=DATA_CHUNK_SIZE):
        vc = chunk[TARGET_COLUMN].value_counts().to_dict()
        total_fraud += int(vc.get(1, 0))
        total_legit += int(vc.get(0, 0))

    if (total_fraud + total_legit) == 0:
        raise ValueError("Dataset is empty")

    # Determine fraud row budget
    fraud_budget: int = total_fraud
    if not use_all_fraud_cases and max_fraud_rows is not None:
        fraud_budget = min(total_fraud, max_fraud_rows)

    # Legitimate sampling probability per row
    legit_actual_target = min(legit_sample_size, total_legit)
    legit_prob: float = legit_actual_target / total_legit if total_legit > 0 else 0.0

    print(
        f"[fraud_aware_sample] fraud rows available: {total_fraud:,}, "
        f"fraud budget: {fraud_budget:,}, "
        f"legit target: {legit_actual_target:,} / {total_legit:,} "
        f"(p={legit_prob:.4f})"
    )

    # ------------------------------------------------------------------
    # Pass 2: collect rows
    # ------------------------------------------------------------------
    fraud_collected: List[pd.DataFrame] = []
    legit_collected: List[pd.DataFrame] = []
    fraud_remaining = fraud_budget
    rng = np.random.default_rng(random_state)

    for chunk_idx, chunk in enumerate(
        pd.read_csv(p, usecols=usecols, chunksize=DATA_CHUNK_SIZE)
    ):
        fraud_chunk = chunk[chunk[TARGET_COLUMN] == 1]
        legit_chunk = chunk[chunk[TARGET_COLUMN] == 0]

        # --- fraud rows ---
        if fraud_remaining > 0 and not fraud_chunk.empty:
            take = min(fraud_remaining, len(fraud_chunk))
            if take >= len(fraud_chunk):
                fraud_collected.append(fraud_chunk)
            else:
                seed = int(random_state + chunk_idx)
                fraud_collected.append(fraud_chunk.sample(n=take, random_state=seed))
            fraud_remaining -= take

        # --- legitimate rows: probabilistic per-chunk sampling ---
        if legit_prob > 0 and not legit_chunk.empty:
            # draw a Bernoulli mask for this chunk
            mask = rng.random(len(legit_chunk)) < legit_prob
            sel = legit_chunk.iloc[mask]
            if not sel.empty:
                legit_collected.append(sel)

    # Combine
    parts = fraud_collected + legit_collected
    if not parts:
        raise ValueError("No rows were collected during fraud-aware sampling.")

    df = pd.concat(parts, axis=0, ignore_index=True)

    # Trim legitimate rows if we overshot
    actual_legit = int((df[TARGET_COLUMN] == 0).sum())
    if actual_legit > legit_actual_target:
        legit_mask = df[TARGET_COLUMN] == 0
        fraud_mask = ~legit_mask
        legit_df = df[legit_mask].sample(
            n=legit_actual_target, random_state=random_state
        )
        df = pd.concat([df[fraud_mask], legit_df], axis=0, ignore_index=True)

    print(
        f"[fraud_aware_sample] final dataset: {len(df):,} rows "
        f"(fraud={int((df[TARGET_COLUMN]==1).sum()):,}, "
        f"legit={int((df[TARGET_COLUMN]==0).sum()):,})"
    )

    # Shuffle
    df = df.sample(frac=1, random_state=random_state).reset_index(drop=True)

    # Apply duplicate-row policy
    df = check_duplicate_rows(df, DUPLICATE_ROW_POLICY)

    # Optimize dtypes
    if OPTIMIZE_DTYPES:
        df = optimize_dtypes(df)

    return df


# ---------------------------------------------------------------------------
# Unified training data loader
# ---------------------------------------------------------------------------


def load_training_data() -> pd.DataFrame:
    """Load training data according to the configured ``SAMPLING_STRATEGY``.

    Strategies
    ----------
    ``"fraud_aware"``
        Uses :func:`fraud_aware_sample_from_csv`. Keeps all fraud rows and
        samples ``LEGIT_SAMPLE_SIZE`` legitimate rows.
    ``"proportional"``
        Uses the legacy two-pass chunked proportional sampler. Draws a
        stratified sample of ``TRAIN_SAMPLE_SIZE`` rows.

    Raises
    ------
    ValueError
        If ``SAMPLING_STRATEGY`` is not a recognised value.
    FileNotFoundError
        If the raw CSV does not exist.
    """
    strategy = SAMPLING_STRATEGY.lower()

    if strategy == "fraud_aware":
        return fraud_aware_sample_from_csv()

    if strategy == "proportional":
        return _load_proportional()

    raise ValueError(
        f"Unsupported SAMPLING_STRATEGY: '{SAMPLING_STRATEGY}'. "
        "Choose 'fraud_aware' or 'proportional'."
    )


def _load_proportional() -> pd.DataFrame:
    """Legacy proportional stratified sampler (preserved for backward compat)."""
    p = Path(RAW_DATA_PATH)
    if not p.exists():
        raise FileNotFoundError(f"Data file not found at: {p}")

    use_efficient = should_use_memory_efficient_loading(p)

    if not use_efficient:
        X, y = load_data(p)
        df = X.copy()
        df[TARGET_COLUMN] = pd.Series(y).values
        df = drop_unusable_columns(df)
        df_sampled = stratified_sample(df, TARGET_COLUMN, TRAIN_SAMPLE_SIZE, RANDOM_STATE)
        df_sampled = check_duplicate_rows(df_sampled, DUPLICATE_ROW_POLICY)
        if OPTIMIZE_DTYPES:
            df_sampled = optimize_dtypes(df_sampled)
        return df_sampled

    # Memory-efficient two-pass proportional approach
    usecols = get_training_columns()

    cols_in_file = pd.read_csv(p, nrows=0).columns.tolist()
    missing_required = set(REQUIRED_COLUMNS) - set(cols_in_file)
    if missing_required:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing_required)}")

    # pass 1: count class distribution
    class_counts: Dict[int, int] = {}
    total = 0
    for chunk in pd.read_csv(p, usecols=usecols, chunksize=DATA_CHUNK_SIZE):
        vc = chunk[TARGET_COLUMN].value_counts().to_dict()
        for k, v in vc.items():
            class_counts[int(k)] = class_counts.get(int(k), 0) + int(v)
        total += len(chunk)

    if total == 0:
        raise ValueError("Loaded dataset is empty")

    desired_total = TRAIN_SAMPLE_SIZE if TRAIN_SAMPLE_SIZE is not None else total
    desired_total = min(desired_total, total)

    desired_float = {k: (v / total) * desired_total for k, v in class_counts.items()}
    desired_int = {k: int(np.floor(v)) for k, v in desired_float.items()}
    remainder = int(desired_total - sum(desired_int.values()))
    residuals = sorted(desired_float.items(), key=lambda x: x[1] - np.floor(x[1]), reverse=True)
    for k, _ in residuals:
        if remainder <= 0:
            break
        if desired_int[k] < class_counts[k]:
            desired_int[k] += 1
            remainder -= 1

    for k in list(desired_int.keys()):
        if desired_int[k] > class_counts[k]:
            desired_int[k] = class_counts[k]

    # pass 2: collect per-class samples
    remaining = dict(desired_int)
    collected = []
    chunk_idx = 0
    for chunk in pd.read_csv(p, usecols=usecols, chunksize=DATA_CHUNK_SIZE):
        if all(v <= 0 for v in remaining.values()):
            break
        for cls, need in list(remaining.items()):
            if need <= 0:
                continue
            chunk_cls = chunk[chunk[TARGET_COLUMN] == cls]
            if chunk_cls.empty:
                continue
            take = min(need, len(chunk_cls))
            seed = int(RANDOM_STATE + chunk_idx)
            if take >= len(chunk_cls):
                sel = chunk_cls
            else:
                sel = chunk_cls.sample(n=take, random_state=seed)
            collected.append(sel)
            remaining[cls] -= len(sel)
        chunk_idx += 1

    if not collected:
        sample_df = pd.read_csv(p, usecols=usecols, nrows=desired_total)
    else:
        sample_df = pd.concat(collected, axis=0)

    if len(sample_df) > desired_total:
        sample_df = stratified_sample(sample_df, TARGET_COLUMN, desired_total, RANDOM_STATE)

    sample_df = check_duplicate_rows(sample_df, DUPLICATE_ROW_POLICY)

    if OPTIMIZE_DTYPES:
        sample_df = optimize_dtypes(sample_df)

    return sample_df


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

__all__ = [
    "load_data",
    "validate_dataset",
    "validate_dataset_schema",
    "split_features_target",
    "check_duplicate_rows",
    "drop_unusable_columns",
    "stratified_sample",
    "optimize_dtypes",
    "get_training_columns",
    "should_use_memory_efficient_loading",
    "load_training_data",
    "fraud_aware_sample_from_csv",
]
