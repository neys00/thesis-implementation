import torch
from torchvision import transforms
from PIL import Image
import os
from pathlib import Path

# ============ CONFIGURATION ============
INPUT_FOLDER = "validationarms"
OUTPUT_FOLDER = "resized_images_validationarms"
NEW_SIZE = (512, 512)
IMAGE_EXTENSION = ".jpg"
# =======================================

def resize_images():
    """Resize all images in the input folder using PyTorch"""
    
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    print(f"Output folder created: {OUTPUT_FOLDER}")

    resize_transform = transforms.Compose([
        transforms.Resize(NEW_SIZE),
        transforms.ToTensor(),
        transforms.ToPILImage()
    ])

    image_files = sorted([f for f in os.listdir(INPUT_FOLDER) 
                         if f.endswith(IMAGE_EXTENSION)])
    
    total_images = len(image_files)
    print(f"Found {total_images} images to resize")
    print(f"Target size: {NEW_SIZE}")
    print("Starting resize process...\n")
    
    for idx, filename in enumerate(image_files, 1):
        try:
            input_path = os.path.join(INPUT_FOLDER, filename)
            image = Image.open(input_path)
            
            resized_image = resize_transform(image)
            
            output_path = os.path.join(OUTPUT_FOLDER, filename)
            resized_image.save(output_path)
            
            if idx % 10 == 0 or idx == total_images:
                print(f"Progress: {idx}/{total_images} images processed ({idx/total_images*100:.1f}%)")
                
        except Exception as e:
            print(f"Error processing {filename}: {str(e)}")
    
    print(f"\n✓ Done! All images resized and saved to '{OUTPUT_FOLDER}'")

if __name__ == "__main__":
    resize_images()