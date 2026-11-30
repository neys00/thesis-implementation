# IMPRINT. — A Hybrid Tattoo Preview System

## Overview

This repository contains the implementation of a hybrid tattoo preview system that integrates U-Net-based segmentation, 2D geometric warping, and CycleGAN image-to-image translation to digitally project tattoo designs onto designated body areas.

---

## System Architecture

1. **Data Preprocessing**
   - Prepares raw images to ensure they are properly formatted for input into the different models.

2. **Tattoo Extraction**
   - Uses a U-Net-based segmentation model to extract tattoo designs from real tattoo images by separating the tattoo ink from the surrounding skin.

3. **2D Geometric Warping**
   - Applies Thin-Plate Spline (TPS) transformation to adapt tattoo designs to the anatomical contours of target body part images.

4. **Image Compositing**
   - Combines the warped tattoo design with the target body part image to produce an initial tattoo preview.

5. **Image-to-Image Translation**
   - Uses a Cycle-Consistent Generative Adversarial Network (CycleGAN) to translate TPS-generated tattoo previews toward the visual characteristics of real tattoo photographs.

---

## System Features

- Body part image and tattoo design uploads
- Interactive tattoo placement
- Size, rotation, and opacity adjustments
- Tattoo preview generation
- Output comparison and image export

---

## Technologies Used

- Python
- PyTorch
- U-Net
- Thin-Plate Spline (TPS)
- CycleGAN
- Streamlit
- HTML, CSS, and JavaScript

---

## Authors

- Jyreneah Angel
- Nicole Grace Joligon

**Adviser:** Christine D. Bandalan, M.Eng.
