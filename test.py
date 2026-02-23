import torch
from torchvision import transforms
from PIL import Image
import os
from pathlib import Path

# ============ CONFIGURATION ============
# Change these settings to match your needs

INPUT_FOLDER = "validationarms"                    # Folder containing your original tattoo images
OUTPUT_FOLDER = "resized_images_validationarms"    # Folder where resized images will be saved
NEW_SIZE = (512, 512)                    # Target size (width, height) in pixels
IMAGE_EXTENSION = ".jpg"                 # File extension of your images

# =======================================

def resize_images():
    """Resize all images in the input folder using PyTorch"""
    
    # Create output folder if it doesn't exist
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    print(f"Output folder created: {OUTPUT_FOLDER}")
    
    # Define the resize transformation
    resize_transform = transforms.Compose([
        transforms.Resize(NEW_SIZE),           # Resize to target size
        transforms.ToTensor(),                 # Convert to PyTorch tensor
        transforms.ToPILImage()                # Convert back to PIL Image for saving
    ])
    
    # Get list of all image files
    image_files = sorted([f for f in os.listdir(INPUT_FOLDER) 
                         if f.endswith(IMAGE_EXTENSION)])
    
    total_images = len(image_files)
    print(f"Found {total_images} images to resize")
    print(f"Target size: {NEW_SIZE}")
    print("Starting resize process...\n")
    
    # Process each image
    for idx, filename in enumerate(image_files, 1):
        try:
            # Load the image
            input_path = os.path.join(INPUT_FOLDER, filename)
            image = Image.open(input_path)
            
            # Apply resize transformation
            resized_image = resize_transform(image)
            
            # Save the resized image
            output_path = os.path.join(OUTPUT_FOLDER, filename)
            resized_image.save(output_path)
            
            # Print progress
            if idx % 10 == 0 or idx == total_images:
                print(f"Progress: {idx}/{total_images} images processed ({idx/total_images*100:.1f}%)")
                
        except Exception as e:
            print(f"Error processing {filename}: {str(e)}")
    
    print(f"\n✓ Done! All images resized and saved to '{OUTPUT_FOLDER}'")

if __name__ == "__main__":
    resize_images()