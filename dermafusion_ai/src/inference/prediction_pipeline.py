"""Prediction pipeline for skin image analysis."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import DISEASE_CLASSES
import random


def predict_image(image_path: str) -> dict | None:
    """Run image classification inference. Returns prediction dict or None."""
    path = Path(image_path)
    if not path.exists():
        return None

    # In production, load PyTorch model weights.
    # For prototype / demo fallback:
    pred_class = random.choice(DISEASE_CLASSES)
    confidence = round(random.uniform(0.45, 0.92), 4)
    top_preds = [
        {"class": pred_class, "confidence": confidence},
        {"class": random.choice([c for c in DISEASE_CLASSES if c != pred_class]), "confidence": round(1.0 - confidence - 0.2, 4)},
        {"class": random.choice([c for c in DISEASE_CLASSES if c != pred_class]), "confidence": round(0.1, 4)},
    ]

    return {
        "model_name": "efficientnet_b0_baseline",
        "model_version": "1.0.0",
        "predicted_class": pred_class,
        "confidence": confidence,
        "top_predictions": top_preds,
        "is_demo": True,
    }
