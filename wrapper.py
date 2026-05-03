import io
import torch
import torchvision
import skimage.io
import numpy as np
import sys
import os

import torchxrayvision as xrv

# Initialize the model once
print("Loading TorchXRayVision DenseNet121 model...")
model = xrv.models.DenseNet(weights="densenet121-res224-all")
model.eval()

# Check if CUDA is available
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = model.to(device)
print(f"Model loaded on {device}")

# Prepare the transformation pipeline
transform = torchvision.transforms.Compose([
    xrv.datasets.XRayCenterCrop(),
    xrv.datasets.XRayResizer(224)
])

def validate_image(image_bytes: bytes) -> tuple[bool, str, str]:
    """
    Validates if an image is likely a chest X-ray based on color and intensity distribution.
    Returns: (is_valid, warning_msg, error_msg)
    """
    try:
        img = skimage.io.imread(io.BytesIO(image_bytes))
    except Exception:
        return False, None, "Invalid image file format or corrupted file."
        
    warning_msg = None
    
    # Soft check: Colored images (photos, certificates)
    if len(img.shape) == 3 and img.shape[2] >= 3:
        rg_diff = np.mean(np.abs(img[:, :, 0].astype(np.float32) - img[:, :, 1].astype(np.float32)))
        rb_diff = np.mean(np.abs(img[:, :, 0].astype(np.float32) - img[:, :, 2].astype(np.float32)))
        if rg_diff > 5 or rb_diff > 5:
            warning_msg = "Image contains color. True X-rays are grayscale. This may be a photo or document."
            
    # Soft check: Mostly white documents or completely solid images
    if warning_msg is None:
        mean_val = np.mean(img)
        std_val = np.std(img)
        
        max_val = np.max(img)
        if max_val > 1.0:
            if mean_val > 240 or std_val < 10:
                warning_msg = "Image has unusual intensity (too bright or uniform). It may not be a valid X-ray."
                
    return True, warning_msg, None

def predict_image(image_bytes: bytes) -> dict:
    """
    Takes raw image bytes, preprocesses according to torchxrayvision requirements,
    and returns a dictionary of pathology probabilities.
    """
    # Load image from bytes
    img = skimage.io.imread(io.BytesIO(image_bytes))
    
    # Preprocess image
    img = xrv.datasets.normalize(img, 255)  # convert 8-bit image to [-1024, 1024] range
    
    # Handle single color channel
    if len(img.shape) == 3:
        img = img.mean(2)
        
    img = img[None, ...] # Add channel dimension (1, H, W)
    
    # Apply transforms
    img = transform(img)
    img = torch.from_numpy(img).float()
    img = img[None, ...].to(device) # Add batch dimension (1, 1, H, W)
    
    # Inference
    with torch.no_grad():
        outputs = model(img)
        
    # Zip pathologies with predictions
    preds = outputs[0].cpu().detach().numpy()
    results = dict(zip(model.pathologies, preds))
    
    # Convert float32 to standard python float for JSON serialization
    results = {k: float(v) for k, v in results.items()}
    return results
