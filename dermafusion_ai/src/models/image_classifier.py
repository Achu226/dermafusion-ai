"""Image classification model and registry for DermaFusion AI."""
import torch
import torch.nn as nn
from torchvision import models
import logging

logger = logging.getLogger(__name__)


class SkinDiseaseClassifier(nn.Module):
    """Skin disease classification model using EfficientNet or ResNet backbone."""

    def __init__(self, num_classes: int = 23, architecture: str = "efficientnet_b0", pretrained: bool = True):
        super().__init__()
        self.num_classes = num_classes
        self.architecture = architecture

        try:
            if "efficientnet" in architecture:
                if pretrained:
                    weights = models.EfficientNet_B0_Weights.DEFAULT
                    self.backbone = models.efficientnet_b0(weights=weights)
                else:
                    self.backbone = models.efficientnet_b0(weights=None)
                in_features = self.backbone.classifier[1].in_features
                self.backbone.classifier[1] = nn.Linear(in_features, num_classes)
            else:
                if pretrained:
                    weights = models.ResNet50_Weights.DEFAULT
                    self.backbone = models.resnet50(weights=weights)
                else:
                    self.backbone = models.resnet50(weights=None)
                in_features = self.backbone.fc.in_features
                self.backbone.fc = nn.Linear(in_features, num_classes)
            self.is_loaded = True
        except Exception as e:
            logger.warning(f"Could not load pretrained weights ({e}), initializing randomly.")
            if "efficientnet" in architecture:
                self.backbone = models.efficientnet_b0(weights=None)
                in_features = self.backbone.classifier[1].in_features
                self.backbone.classifier[1] = nn.Linear(in_features, num_classes)
            else:
                self.backbone = models.resnet50(weights=None)
                in_features = self.backbone.fc.in_features
                self.backbone.fc = nn.Linear(in_features, num_classes)
            self.is_loaded = False

    def forward(self, x):
        return self.backbone(x)

    def predict(self, image_tensor: torch.Tensor):
        self.eval()
        with torch.no_grad():
            if image_tensor.dim() == 3:
                image_tensor = image_tensor.unsqueeze(0)
            logits = self(image_tensor)
            probs = torch.softmax(logits, dim=1)
            confidence, pred_idx = torch.max(probs, dim=1)
            top_probs, top_indices = torch.topk(probs, k=min(5, self.num_classes), dim=1)
            return pred_idx.item(), confidence.item(), top_indices[0].tolist(), top_probs[0].tolist()
