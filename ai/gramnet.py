import torch
import torch.nn as nn
import torch.nn.functional as F

def gram_matrix(input_tensor):
    """
    Compute Gram Matrix from feature map with batch support.
    input: (Batch, Channels, Height, Width)
    returns: (Batch, Channels, Channels)
    """
    b, c, h, w = input_tensor.size()
    # Flatten spatial dimensions
    features = input_tensor.view(b, c, h * w)
    
    # Batch matrix multiplication: (B, C, N) @ (B, N, C) -> (B, C, C)
    G = torch.bmm(features, features.transpose(1, 2))
    
    # Normalize
    return G.div(c * h * w)

class TextureExtractor(nn.Module):
    def __init__(self, model):
        super(TextureExtractor, self).__init__()
        self.features = nn.Sequential(*list(model.children())[:-2]) # Extract up to last conv layers
        
    def forward(self, x):
        return self.features(x)
