import torch
import torchvision.models as models
import torch.nn as nn

def get_model():
    # Using ResNet18 as the backbone CNN
    model = models.resnet18(pretrained=True)
    model.eval()
    return model

class FakeImageDetector(nn.Module):
    def __init__(self, backbone):
        super(FakeImageDetector, self).__init__()
        self.backbone = backbone
        # We use the backbone to extract features and classify
        # In a real scenario, we might have a custom head for "Fake vs Real"
        # For MVP, we'll use the feature maps to derive a "Naturalness Score"
        
    def forward(self, x):
        return self.backbone(x)
