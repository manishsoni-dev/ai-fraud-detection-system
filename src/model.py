"""Model construction utilities.

This module provides a factory to build a leakage-safe, imbalanced-learn
classification pipeline that can be fitted downstream inside a training
workflow. The function does not fit or load data; it only composes the
unfitted pipeline.
"""

from typing import Any, Union

from imblearn.pipeline import Pipeline as ImbPipeline
from imblearn.over_sampling import SMOTE
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier


def build_model(preprocessor: Union[ColumnTransformer, Any], random_state: int = 42) -> ImbPipeline:
    """Build an imbalanced-learn Pipeline with preprocessing, SMOTE, and a classifier.

    Parameters
    ----------
    preprocessor : ColumnTransformer or transformer-like
        An unfitted preprocessor (e.g., a `ColumnTransformer`) that will
        be applied to feature data as the first step in the pipeline.
    random_state : int, optional
        Seed for reproducibility, by default 42.

    Returns
    -------
    imblearn.pipeline.Pipeline
        An unfitted pipeline with steps: ``preprocessor``, ``sampler``, ``classifier``.
    """
    # Classifier configuration tuned for imbalanced binary classification tasks
    clf = RandomForestClassifier(
        n_estimators=200,
        min_samples_split=5,
        class_weight="balanced",
        random_state=random_state,
        n_jobs=-1,
    )

    sampler = SMOTE(random_state=random_state)

    pipeline = ImbPipeline(steps=[("preprocessor", preprocessor), ("sampler", sampler), ("classifier", clf)])
    return pipeline


__all__ = ["build_model"]
