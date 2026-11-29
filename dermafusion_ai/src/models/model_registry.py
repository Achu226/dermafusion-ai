"""Model registry for managing trained AI models."""
import os
from pathlib import Path
import logging
from config import MODELS_DIR, DISEASE_CLASSES

logger = logging.getLogger(__name__)


class ModelRegistry:
    """Registry to manage available model weights and metadata."""

    def __init__(self, models_dir: Path = MODELS_DIR):
        self.models_dir = models_dir
        self.models_dir.mkdir(parents=True, exist_ok=True)

    def list_available_models(self):
        models_found = []
        for p in self.models_dir.glob("*.pt"):
            models_found.append({
                "name": p.stem,
                "path": str(p),
                "size_mb": round(p.stat().st_size / (1024 * 1024), 2)
            })
        if not models_found:
            # Return demo model entry
            models_found.append({
                "name": "efficientnet_b0_demo",
                "path": "demo_mode",
                "size_mb": 0.0
            })
        return models_found

    def get_class_mapping(self):
        return {i: name for i, name in enumerate(DISEASE_CLASSES)}
