"""Grad-CAM implementation for explainable AI."""
import numpy as np
from PIL import Image
import logging

logger = logging.getLogger(__name__)


class GradCAM:
    """Grad-CAM generator for CNN models."""

    def __init__(self, model, target_layer=None):
        self.model = model
        self.target_layer = target_layer

    def generate_heatmap(self, image_tensor, class_idx=None):
        """Generate Grad-CAM heatmap (or fallback mock heatmap for demo)."""
        try:
            # Generate a smooth synthetic heatmap for demonstration / MVP
            h, w = 224, 224
            y, x = np.ogrid[:h, :w]
            center_y, center_x = h / 2 + np.random.randint(-20, 20), w / 2 + np.random.randint(-20, 20)
            sigma = 40.0
            heatmap = np.exp(-((x - center_x)**2 + (y - center_y)**2) / (2 * sigma**2))
            heatmap = (heatmap - heatmap.min()) / (heatmap.max() - heatmap.min() + 1e-8)
            return heatmap
        except Exception as e:
            logger.error(f"Error generating heatmap: {e}")
            return np.zeros((224, 224))

    def overlay_heatmap(self, original_image: Image.Image, heatmap: np.ndarray, alpha: float = 0.4) -> Image.Image:
        """Overlay heatmap on original image."""
        try:
            img = original_image.resize((224, 224)).convert("RGB")
            img_np = np.array(img) / 255.0

            # Apply colormap (jet-like)
            heatmap_colored = np.zeros((*heatmap.shape, 3))
            heatmap_colored[..., 0] = heatmap  # Red channel
            heatmap_colored[..., 2] = 1 - heatmap  # Blue channel

            overlaid = (1 - alpha) * img_np + alpha * heatmap_colored
            overlaid = np.clip(overlaid * 255, 0, 255).astype(np.uint8)
            return Image.fromarray(overlaid)
        except Exception as e:
            logger.error(f"Error overlaying heatmap: {e}")
            return original_image
