import pandas as pd

from src.features import add_domain_features, build_preprocessor
from src.model import build_model
from src.data_loader import optimize_dtypes, get_training_columns
from src.data_loader import check_duplicate_rows, split_features_target
import pytest
from src.config import DROP_COLUMNS


def test_pipeline_structure():
    """Verify the assembled pipeline has preprocessor, sampler, and classifier steps.

    This test uses an in-memory DataFrame and does not fit the pipeline.
    It keeps runtime small and deterministic.
    """
    df = pd.DataFrame(
        {
            "amount": [100, 250, 500],
            "type": ["PAYMENT", "TRANSFER", "CASH_OUT"],
            "oldbalanceOrg": [1000, 2000, 3000],
            "newbalanceOrig": [900, 1750, 2500],
            "oldbalanceDest": [0, 500, 1000],
            "newbalanceDest": [100, 750, 1500],
        }
    )

    X = add_domain_features(df)
    preprocessor = build_preprocessor(X)
    pipeline = build_model(preprocessor, random_state=42)

    assert "preprocessor" in pipeline.named_steps
    assert "sampler" in pipeline.named_steps
    assert "classifier" in pipeline.named_steps


def test_optimize_dtypes_and_columns():
    df = pd.DataFrame(
        {
            "amount": [100, 250, 500],
            "type": ["PAYMENT", "TRANSFER", "CASH_OUT"],
            "oldbalanceOrg": [1000, 2000, 3000],
            "newbalanceOrig": [900, 1750, 2500],
            "oldbalanceDest": [0, 500, 1000],
            "newbalanceDest": [100, 750, 1500],
            "isFraud": [0, 1, 0],
            "nameOrig": ["id1", "id2", "id3"],
            "nameDest": ["d1", "d2", "d3"],
        }
    )

    optimized = optimize_dtypes(df)
    # 'type' should be converted to category
    assert optimized["type"].dtype.name == "category"
    # high-cardinality identifier columns should not be converted
    for col in DROP_COLUMNS:
        if col in optimized.columns:
            assert optimized[col].dtype.name == "object"


def test_get_training_columns_excludes_drop_columns():
    cols = get_training_columns()
    # required target exists
    assert "isFraud" in cols
    # drop columns excluded
    for c in DROP_COLUMNS:
        assert c not in cols


def test_check_duplicate_rows_warn(capfd):
    df = pd.DataFrame(
        {
            "amount": [100, 100, 250],
            "oldbalanceOrg": [1000, 1000, 2000],
            "newbalanceOrig": [900, 900, 1750],
            "oldbalanceDest": [0, 0, 500],
            "newbalanceDest": [100, 100, 750],
            "isFraud": [0, 0, 1],
        }
    )
    res = check_duplicate_rows(df.copy(), policy="warn")
    assert len(res) == len(df)
    captured = capfd.readouterr()
    assert "Warning: dataset contains" in captured.out


def test_check_duplicate_rows_drop():
    df = pd.DataFrame(
        {
            "amount": [100, 100, 250],
            "oldbalanceOrg": [1000, 1000, 2000],
            "newbalanceOrig": [900, 900, 1750],
            "oldbalanceDest": [0, 0, 500],
            "newbalanceDest": [100, 100, 750],
            "isFraud": [0, 0, 1],
        }
    )
    res = check_duplicate_rows(df.copy(), policy="drop")
    assert res.duplicated().sum() == 0
    assert len(res) < len(df)


def test_check_duplicate_rows_error():
    df = pd.DataFrame(
        {
            "amount": [100, 100, 250],
            "oldbalanceOrg": [1000, 1000, 2000],
            "newbalanceOrig": [900, 900, 1750],
            "oldbalanceDest": [0, 0, 500],
            "newbalanceDest": [100, 100, 750],
            "isFraud": [0, 0, 1],
        }
    )
    with pytest.raises(ValueError):
        check_duplicate_rows(df.copy(), policy="error")


def test_split_features_target_allows_duplicate_looking_rows():
    df = pd.DataFrame(
        {
            "amount": [100, 100, 250],
            "oldbalanceOrg": [1000, 1000, 2000],
            "newbalanceOrig": [900, 900, 1750],
            "oldbalanceDest": [0, 0, 500],
            "newbalanceDest": [100, 100, 750],
            "isFraud": [0, 0, 1],
        }
    )
    X, y = split_features_target(df)
    assert "isFraud" not in X.columns
    assert len(y) == len(df)
