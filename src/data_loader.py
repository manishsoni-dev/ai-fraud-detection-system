"""Data loading utilities.

This module provides a small, focused data-loading layer used by the
training and evaluation code. Functions are intentionally minimal and
validate inputs early so later steps can assume a clean `X, y` pair.
"""

from pathlib import Path
from typing import Tuple, Union, Optional, List, Dict

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from .config import (
    RAW_DATA_PATH,
    TARGET_COLUMN,
    REQUIRED_COLUMNS,
    DROP_COLUMNS,
    TRAIN_SAMPLE_SIZE,
    USE_MEMORY_EFFICIENT_LOADING,
    DATA_CHUNK_SIZE,
    MEMORY_EFFICIENT_FILE_SIZE_MB,
    OPTIMIZE_DTYPES,
    RANDOM_STATE,
)
from .config import DUPLICATE_ROW_POLICY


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
    # validate and normalize dataset; validate_dataset() returns a (possibly
    # cleaned) DataFrame for backward compatibility with duplicate policies.
    df = validate_dataset(df)
    X, y = split_features_target(df)
    return X, y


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


def split_features_target(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """Split DataFrame into features `X` and target `y`.

    The function validates the input before splitting.
    """
    validate_dataset_schema(df)
    X = df.drop(columns=[TARGET_COLUMN])
    y = df[TARGET_COLUMN].copy()
    return X, y


__all__ = ["load_data", "validate_dataset", "split_features_target", "validate_dataset_schema", "check_duplicate_rows"]


def drop_unusable_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of ``df`` with high-cardinality identifier columns dropped.

    The function is defensive: it copies the input DataFrame and only drops
    columns that actually exist in the data. This prevents accidental
    KeyErrors when optional columns are not present.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")

    from .config import DROP_COLUMNS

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

    # train_test_split accepts integer train_size; use it to obtain a stratified
    # subset of the requested size. This will raise a clear error if the
    # requested sample size is incompatible with stratification (e.g. too small).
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
        # heuristic: low cardinality if distinct values <= 5% of rows or <= 20 unique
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
    # useful optional columns
    useful_optional = ["step", "type", "isFlaggedFraud"]

    cols = list(REQUIRED_COLUMNS)
    for col in useful_optional:
        if col not in cols:
            cols.append(col)

    # ensure target column is included
    if TARGET_COLUMN not in cols:
        cols.append(TARGET_COLUMN)

    # exclude DROP_COLUMNS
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
        # if the file is not accessible, fall back to conservative behavior
        return True
    return size_mb > MEMORY_EFFICIENT_FILE_SIZE_MB


def load_training_data() -> pd.DataFrame:
    """Load training data in a memory-safe way and return a DataFrame.

    Behavior:
    - Uses `RAW_DATA_PATH`.
    - If memory-efficient loading is not needed, falls back to `load_data()`
      and applies column dropping and stratified sampling.
    - If memory-efficient loading is needed, reads the CSV in chunks using
      `DATA_CHUNK_SIZE`, only loads training columns, and performs a
      deterministic two-pass stratified sampling to preserve class balance.
    """
    p = Path(RAW_DATA_PATH)
    if not p.exists():
        raise FileNotFoundError(f"Data file not found at: {p}")

    use_efficient = should_use_memory_efficient_loading(p)

    if not use_efficient:
        # simple path: load, drop unusable columns, then stratified sample
        X, y = load_data(p)
        df = X.copy()
        df[TARGET_COLUMN] = pd.Series(y).values
        df = drop_unusable_columns(df)
        df_sampled = stratified_sample(df, TARGET_COLUMN, TRAIN_SAMPLE_SIZE, RANDOM_STATE)
        # apply duplicate-row policy after column dropping and sampling
        df_sampled = check_duplicate_rows(df_sampled, DUPLICATE_ROW_POLICY)
        if OPTIMIZE_DTYPES:
            df_sampled = optimize_dtypes(df_sampled)
        return df_sampled

    # Memory-efficient path: two-pass approach
    usecols = get_training_columns()

    # validate required columns exist in file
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

    # determine target sample size
    desired_total = TRAIN_SAMPLE_SIZE if TRAIN_SAMPLE_SIZE is not None else total
    desired_total = min(desired_total, total)

    # compute desired per-class allocation (proportional) with residual balancing
    desired_float = {k: (v / total) * desired_total for k, v in class_counts.items()}
    desired_int = {k: int(np.floor(v)) for k, v in desired_float.items()}
    remainder = int(desired_total - sum(desired_int.values()))
    # residuals
    residuals = sorted(desired_float.items(), key=lambda x: x[1] - np.floor(x[1]), reverse=True)
    for k, _ in residuals:
        if remainder <= 0:
            break
        # don't exceed available
        if desired_int[k] < class_counts[k]:
            desired_int[k] += 1
            remainder -= 1

    # cap at available counts
    for k in list(desired_int.keys()):
        if desired_int[k] > class_counts[k]:
            desired_int[k] = class_counts[k]

    # pass 2: iterate chunks and collect class-wise samples up to desired_int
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
            # sample deterministically per-chunk for reproducibility
            seed = int(RANDOM_STATE + chunk_idx)
            if take >= len(chunk_cls):
                sel = chunk_cls
            else:
                sel = chunk_cls.sample(n=take, random_state=seed)
            collected.append(sel)
            remaining[cls] -= len(sel)
        chunk_idx += 1

    if not collected:
        # fallback: read small sample with stratified sampling on a single pass
        sample_df = pd.read_csv(p, usecols=usecols, nrows=desired_total)
    else:
        sample_df = pd.concat(collected, axis=0)

    # if we overshot due to chunk granularity, trim per-class
    if len(sample_df) > desired_total:
        sample_df = stratified_sample(sample_df, TARGET_COLUMN, desired_total, RANDOM_STATE)

    # apply duplicate-row policy after selection/sampling
    sample_df = check_duplicate_rows(sample_df, DUPLICATE_ROW_POLICY)

    if OPTIMIZE_DTYPES:
        sample_df = optimize_dtypes(sample_df)

    return sample_df


__all__.extend([
    "drop_unusable_columns",
    "stratified_sample",
    "optimize_dtypes",
    "get_training_columns",
    "should_use_memory_efficient_loading",
    "load_training_data",
])
