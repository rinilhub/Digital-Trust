import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, transforms, models
import os
from gramnet import gram_matrix # Uses your existing Gram Matrix logic

# 1. DATA PREPARATION (from local 'data/' folder)
# Structure: data/REAL/*.jpg and data/FAKE/*.jpg
DATA_DIR = 'data'

def get_dataloaders(batch_size=32):
    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    if not os.path.exists(DATA_DIR) or len(os.listdir(DATA_DIR)) < 2:
        print(f"Error: Please ensure the '{DATA_DIR}/REAL' and '{DATA_DIR}/FAKE' folders exist and contain images.")
        return None, None

    full_dataset = datasets.ImageFolder(DATA_DIR, transform=transform)
    
    # Split: 80% Train, 20% Validation
    train_size = int(0.8 * len(full_dataset))
    test_size = len(full_dataset) - train_size
    train_dataset, test_dataset = random_split(full_dataset, [train_size, test_size])

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)
    
    print(f"Dataset loaded: {len(train_dataset)} training images, {len(test_dataset)} validation images.")
    return train_loader, test_loader

# 2. DEFINE GRAMNET MODEL
class GramNetClassifier(nn.Module):
    def __init__(self):
        super(GramNetClassifier, self).__init__()
        backbone = models.resnet18(pretrained=True)
        self.features = nn.Sequential(*list(backbone.children())[:-2])
        
        # Freeze backbone to focus on texture-based forgery head
        for param in self.features.parameters():
            param.requires_grad = False
            
        self.classifier = nn.Sequential(
            nn.Linear(512 * 512, 512),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(512, 2) 
        )

    def forward(self, x):
        feat_maps = self.features(x)
        gm = gram_matrix(feat_maps) 
        gm_flat = gm.view(gm.size(0), -1)
        return self.classifier(gm_flat)

# 3. TRAINING LOGIC
def train_model(epochs=10):
    train_loader, test_loader = get_dataloaders()
    if not train_loader:
        return

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = GramNetClassifier().to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=0.001)

    print(f"Starting training on {device} for {epochs} epochs...")
    
    for epoch in range(epochs):
        model.train()
        running_loss = 0.0
        for i, (inputs, labels) in enumerate(train_loader):
            inputs, labels = inputs.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            
            running_loss += loss.item()
            if i % 10 == 9:
                print(f"Epoch {epoch+1}, Batch {i+1}, Loss: {running_loss / 10:.3f}")
                running_loss = 0.0
                
    # Save the model weights
    target_path = 'ai/fake_model.pth'
    torch.save(model.state_dict(), target_path)
    print(f"Success! Model weights saved to '{target_path}'.")

if __name__ == "__main__":
    train_model(epochs=10)
