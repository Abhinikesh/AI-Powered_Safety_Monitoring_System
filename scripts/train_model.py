
import shutil
import torch
from pathlib import Path
from ultralytics import YOLO

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_YAML = PROJECT_ROOT / "data" / "data.yaml"
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"

MODELS_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)


def train_ppe_model():
    """Train and validate a YOLOv8 Nano PPE detection model."""

    if not DATA_YAML.exists():
        raise FileNotFoundError(f"Dataset configuration not found: {DATA_YAML}")

    # Select the best available compute device
    if torch.cuda.is_available():
        device = "0"
    elif torch.backends.mps.is_available():
        device = "mps"
    else:
        device = "cpu"

    print(f"Training device: {device.upper()}")

    if device == "cpu":
        print("WARNING: CPU training will be significantly slower.")

    # Load pretrained YOLOv8 Nano weights
    model = YOLO("yolov8n.pt")

    print(f"Starting PPE training using: {DATA_YAML}")

    results = model.train(
        data=str(DATA_YAML),
        epochs=50,
        imgsz=640,
        batch=4,
        patience=10,
        device=device,
        workers=2,
        project=str(PROJECT_ROOT / "runs"),
        name="ppe_detection",
        exist_ok=True,
        seed=42,
        plots=True,
    )

    save_dir = Path(results.save_dir)
    print(f"\nTraining outputs: {save_dir}")

    best_weights = save_dir / "weights" / "best.pt"

    if not best_weights.exists():
        raise FileNotFoundError(
            f"Training did not produce best.pt: {best_weights}"
        )

    # Validate the trained model
    print("\nRunning final validation...")
    trained_model = YOLO(str(best_weights))
    val_results = trained_model.val(
        data=str(DATA_YAML),
        split="val",
        imgsz=640,
        batch=4,
        device=device,
    )

    metrics = val_results.results_dict

    print("\n========== VALIDATION METRICS ==========")
    for key in [
        "metrics/precision(B)",
        "metrics/recall(B)",
        "metrics/mAP50(B)",
        "metrics/mAP50-95(B)",
    ]:
        print(f"{key}: {metrics.get(key, 0.0):.4f}")

    # Copy trained weights after successful validation
    target_weights = MODELS_DIR / "best.pt"
    shutil.copy2(best_weights, target_weights)
    print(f"\nBest model saved to: {target_weights}")

    # Export evaluation artifacts
    artifact_files = [
        "confusion_matrix.png",
        "PR_curve.png",
        "F1_curve.png",
        "results.png",
        "val_batch0_labels.jpg",
        "val_batch0_pred.jpg",
    ]

    print("\n========== EVALUATION ARTIFACTS ==========")
    for filename in artifact_files:
        source = save_dir / filename
        if source.exists():
            shutil.copy2(source, RESULTS_DIR / filename)
            print(f"Saved: {filename}")

    print("\nPPE model training and validation completed.")


if __name__ == "__main__":
    train_ppe_model()
