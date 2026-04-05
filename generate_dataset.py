import os
import numpy as np
from PIL import Image

# The new extended classes. You can edit this list anytime!
CLASSES = [
    'battery_issue', 
    'crack', 
    'crank_issue', 
    'electrical_fault', 
    'good', 
    'healthy', 
    'major_damage', 
    'minor_damage', 
    'oil_leak', 
    'piston_damage'
]

DATASET_DIR = os.path.join(os.path.dirname(__file__), '..', 'dataset')
NUM_IMAGES_PER_CLASS = 20  # A small batch just to verify training runs

def generate_dummy_dataset():
    print(f"Generating dummy dataset in: {os.path.abspath(DATASET_DIR)}")
    
    if not os.path.exists(DATASET_DIR):
        os.makedirs(DATASET_DIR)
        
    for class_name in CLASSES:
        class_dir = os.path.join(DATASET_DIR, class_name)
        if not os.path.exists(class_dir):
            os.makedirs(class_dir)
            print(f"Created category folder: {class_name}")
            
        # Generate dummy images
        for i in range(NUM_IMAGES_PER_CLASS):
            img_path = os.path.join(class_dir, f"dummy_{i:03d}.jpg")
            
            # Create a random noise image just so the neural net has pixels to process
            # Size 224x224 RGB
            random_pixels = np.random.randint(0, 256, (224, 224, 3), dtype=np.uint8)
            img = Image.fromarray(random_pixels)
            img.save(img_path)
            
    print("\nDataset generation complete!")
    print("Replace these dummy images with REAL pictures when you are ready to build the actual model.")

if __name__ == "__main__":
    generate_dummy_dataset()
