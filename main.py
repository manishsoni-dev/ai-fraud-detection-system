def main():
    """Entry point to run training pipeline."""
    from src.train import train_model
    from src.evaluate import evaluate_model, analyze_thresholds
    from src.config import MODEL_PATH, CV_METRICS_PATH

    try:
        metrics = train_model()
    except Exception as e:
        print(f"Training failed: {e}")
        raise

    print("Cross-validation results:")
    for metric, stats in metrics.items():
        mean = stats.get("mean")
        std = stats.get("std")
        print(f" - {metric}: {mean:.4f} ± {std:.4f}")

    print(f"Model saved to: {MODEL_PATH}")
    print(f"Cross-validation metrics saved to: {CV_METRICS_PATH}")

    # Evaluate on held-out test set and analyze thresholds
    try:
        eval_metrics = evaluate_model()
    except Exception as e:
        print(f"Evaluation failed: {e}")
        raise

    try:
        analyze_thresholds()
    except Exception as e:
        print(f"Threshold analysis failed: {e}")
        raise


if __name__ == '__main__':
    main()
