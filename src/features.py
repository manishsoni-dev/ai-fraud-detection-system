"""Feature engineering and preprocessing builders.

This module defines leakage-safe, reusable transformers and helpers for
feature construction and preprocessing. It does not fit or transform data
— it only returns objects that are `sklearn` Pipeline/ColumnTransformer
compatible and can be fitted downstream inside a training pipeline.
"""

from typing import List

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def add_domain_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create domain-specific features and return a new DataFrame copy.

    The function is leakage-safe: it only derives features from existing
    input columns and never inspects the target variable.

    Features added (if source columns exist):
    - `origin_balance_diff` = oldbalanceOrg - newbalanceOrig
    - `dest_balance_diff` = newbalanceDest - oldbalanceDest
    - `log_amount` = log1p(amount)

    Parameters
    ----------
    df : pd.DataFrame
        Input DataFrame containing transaction columns.

    Returns
    -------
    pd.DataFrame
        A shallow copy of `df` with new columns appended when possible.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")

    out = df.copy()

    # origin balance difference: oldbalanceOrg - newbalanceOrig
    if {"oldbalanceOrg", "newbalanceOrig"}.issubset(out.columns):
        out["origin_balance_diff"] = out["oldbalanceOrg"] - out["newbalanceOrig"]

    # destination balance difference: newbalanceDest - oldbalanceDest
    if {"oldbalanceDest", "newbalanceDest"}.issubset(out.columns):
        out["dest_balance_diff"] = out["newbalanceDest"] - out["oldbalanceDest"]

    # log-transformed amount
    if "amount" in out.columns:
        # ensure numeric conversion; do not modify original column
        out["log_amount"] = np.log1p(pd.to_numeric(out["amount"], errors="coerce"))

    return out


def build_preprocessor(X: pd.DataFrame) -> ColumnTransformer:
    """Build an unfitted ColumnTransformer for numeric and categorical data.

    Detection rules:
    - numeric columns: inferred with ``select_dtypes(include=[np.number])``
    - categorical columns: inferred with ``select_dtypes(include=['object','category'])``

    Pipelines:
    - numeric: SimpleImputer(strategy='median') -> StandardScaler()
    - categorical: SimpleImputer(strategy='most_frequent') -> OneHotEncoder(handle_unknown='ignore')

    The returned transformer must be fitted using training data only to avoid
    data leakage. This function does not fit or modify `X`.

    Parameters
    ----------
    X : pd.DataFrame
        Sample feature DataFrame used to infer column lists.

    Returns
    -------
    ColumnTransformer
        An unfitted ColumnTransformer ready to be used inside a Pipeline.
    """
    if not isinstance(X, pd.DataFrame):
        raise TypeError("X must be a pandas DataFrame")

    # detect columns
    numeric_cols: List[str] = X.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols: List[str] = X.select_dtypes(include=["category", "object"])\
        .columns.tolist()

    # numeric pipeline
    numeric_pipeline = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    # categorical pipeline
    categorical_pipeline = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    transformers = []
    if numeric_cols:
        transformers.append(("num", numeric_pipeline, numeric_cols))
    if categorical_cols:
        transformers.append(("cat", categorical_pipeline, categorical_cols))

    preprocessor = ColumnTransformer(transformers=transformers, remainder="drop")
    return preprocessor


__all__ = ["add_domain_features", "build_preprocessor"]
