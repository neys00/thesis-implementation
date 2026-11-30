# A Hybrid Tattoo Preview System Based on 2D Warping, cGAN Translation, and Perceptual Similarity Metrics

[Open the IMPRINT Studio implementation and Windows setup guide](imprint-tattoo-preview-system/README.md)


## Overview

This repository contains the implementation of a hybrid tattoo preview system that integrates U-Net segmentation, Thin-Plate Spline (TPS)-based 2D warping, and Pix2Pix conditional GAN (cGAN) translation to generate anatomically aligned and photorealistic tattoo simulations.

The system addresses limitations in existing tattoo preview technologies, particularly unrealistic projections, poor anatomical alignment, and lack of perceptual validation. By combining geometric transformations with deep learning-based image translation, this framework enhances realism and structural coherence in simulated tattoo outputs.

---

## Objectives

- Extract tattoo designs using a U-Net segmentation model  
- Conform tattoo designs to target body contours using TPS-based geometric warping  
- Enhance visual integration using Pix2Pix conditional GAN translation  
- Evaluate output realism using perceptual similarity metrics (LPIPS and DISTS)  

---

## System Architecture

The system follows a hybrid pipeline:

1. **Tattoo Extraction**
   - U-Net segmentation isolates the tattoo design from the source image.

2. **Geometric Warping**
   - Thin-Plate Spline (TPS) transformation aligns the tattoo design to the anatomical contours of the selected body region.

3. **Image Translation**
   - Pix2Pix conditional GAN refines the warped output to enhance skin blending, shading, and photorealistic integration.

4. **Perceptual Evaluation**
   - Learned Perceptual Image Patch Similarity (LPIPS) and Deep Image Structure and Texture Similarity (DISTS) are used to quantitatively assess visual quality and structural coherence.

---

## Technologies Used

- Python  
- PyTorch  
- U-Net (Segmentation Model)  
- Thin-Plate Spline (TPS) Transformation  
- Pix2Pix Conditional GAN  
- LPIPS & DISTS Perceptual Metrics  

---

## Authors

- Jyreneah Angel  
- Nicole Grace Joligon  

Adviser: Christine D. Bandalan, M.Eng.
