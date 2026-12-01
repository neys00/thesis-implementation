# Implementation provenance

## Interface assets

The navigation mark uses the white IMPRINT logo supplied with the design reference. The wordmark uses a local copy of Afacad Flux from the Google Fonts repository. The font and its license ship with the source package. [Afacad Flux source](https://github.com/google/fonts/tree/main/ofl/afacadflux) · [Bundled license](../static/AfacadFlux-OFL.txt)

## Phase 1. Original segmentation

`models/unet.py` is byte-identical to the provided Drive file and the `implementation-phase1/unet.py` member of the local thesis archive. SHA-256 is `c12c51e2861b6404a8d82e7f62eacc4d1f2b3631699a1111f15e3631a64a411f`. The original encoders, 1024-channel bottleneck, decoder skip connections, bilinear upsampling with aligned corners, and layer names are intact. The training checkpoint was retrieved from the provided Drive link and hashed locally. The loader checked epoch 18, loaded `model_state_dict` strictly, and ran the model on CPU. The deployment wrapper handles normalization, sigmoid, thresholding and mask restoration. [Original U-Net](https://drive.google.com/file/d/1OaJ4s6RDZaXg9-07Xr4CWaYZrNjlcdmC/view) · [Checkpoint](https://drive.google.com/file/d/1SUfG5AWvsC9LwmWfbpxlcZCFNrjpYrZ-/view)

## Phase 2. Original geometry

The linked `Thesis_Implementation_Phase2.ipynb` was retrieved from authenticated Drive. The full-file SHA-256 is `d194c522cce907e160d38a71edb7dc94281f09655a3fd12b09fb0af6e5381357`. The local Downloads copy had matching computational cells. Extraction used the authenticated original. No notebook cell was executed. [Phase 2 notebook](https://colab.research.google.com/drive/1JmuyckSMNo5WEqdkxccGOJiOE7uHM7yu)

| Zero-based cell | Reviewed content | Deployment use |
|---|---|---|
| 16 | Polygon-contained regular target grid | Original function extracted verbatim |
| 20 | Source grid from a white-foreground mask | Original function extracted verbatim |
| 21 | CVAT polygon parsing | Original function extracted verbatim |
| 22 | CVAT point and guide parsing, coordinate scaling, curve interpolation and bounded back mesh deformation | Seven original functions extracted verbatim |
| 25 | Interactive `run_tps_preview` | Computational sequence ported to `pipeline/tps_warping.py`. Colab widgets, filesystem writes, image loading and plotting were excluded. |

`scripts/prepare_tps.py` checks a pinned file hash, parses the selected cells as Python ASTs, selects named top-level definitions and writes their source spans. The imports in the generated module are explicit. The output-free subset carries the original cell indices. Extracting from either reviewed source produces identical module bytes and function hashes. [Function-level manifest](tps_source.json)

### Deployment adaptations to the TPS procedure

- The original dataset generator took an existing annotation mask and a CVAT placement polygon, with point annotations for back guides. Runtime alpha, background processing or U-Net supplies the foreground mask. Runtime placement supplies polygon coordinates directly in canvas space.
- Input photographs are EXIF-oriented and fitted to a 512 × 512 canvas. Artwork retains its aspect ratio. Alpha is composited on white for artwork RGB. Pixels outside the extracted foreground are made white to avoid interpolating original source skin or background into the tattoo. Source-crop coordinates and both control grids are exported.
- The original 7 × 7 fitting function operates in a rotated limb frame when a longitudinal axis is available. The app maps the result back, applies optional user rotation about the grid center and canvas-pixel translation, and rejects out-of-bounds control points. Assisted rectangular regions start aligned to the canvas and can be adjusted with rotation.
- Back guide inputs are reconstructed from scanline intersections with the selected local polygon. Left and right boundaries and their midpoint enter the original guide parser under its expected label names. A confirmed pose contour supplies geometric proxies. With manual boundaries, the proxies come from the user's rectangle. These curves have no measured spine or anatomical landmark status. The original bounded guide deformation runs unchanged.
- Default fit scale 0.38, ink strength 0.95, 4% crop margin with minimum three pixels, inverse destination-to-source OpenCV TPS, linear RGB sampling and nearest-neighbor mask sampling follow cell 25. A hard clip is applied before and after 5 × 5 Gaussian feathering. RGB luminance conversion corresponds to the notebook's BGR conversion.
- The selected mask can retain holes from segmentation or uncovered photograph margins. It further limits the polygon clip. New guards check grid cardinality, finite coordinates, orientation, cell-area variation, inverse control residual, 36 local Jacobians, clipping fraction, and area retention. These are numerical acceptance checks in the deployment implementation.

## Phase 3. Original generator and framing

The local `CycleGAN_Phase3_Optimized_Implementation_V2.ipynb` had SHA-256 `eb9ffd733e063a5e8cc6ff71fbb5329e868391fcc09e5bff4533f3ccc20dd90b`. Cell 16 supplied the exact source of `Residual` and `Generator`, copied into `models/cyclegan.py` with the required PyTorch import. The downloaded original checkpoint had the specified SHA-256 `36fd226f3340a451f8d41be5eb7295969100bbe38a7c4a230b75bbba9c0b731a`. The loader uses the notebook's canonical JSON identity digest, experiment name, config fields, and state-dictionary layout. It checks step 7000 and strictly loads only `G_A2B.` keys after stripping the prefix. [Original checkpoint](https://drive.google.com/file/d/1On5AnEC7wUlrbikvKlCYON7ZQcKMEzNi/view)

The recorded framing recipe was checked against `CycleGAN_Phase3_Independent_Resumable_Domains (3).ipynb`, SHA-256 `5044f289b41c9c8fd3cbfd8696af764e4c34e2a57caf2580852d25d020c69e75`. Its `read_binary_mask` uses gray ≥128, requires foreground and background, and takes half-open bounding boxes. Its `crop_pair` uses a square side rounded up, an origin rounded down, reflection-padded RGB, and black mask padding. The recorded target occupancy already includes the division by context scale 1.15. Runtime uses the uploaded photograph's extent so reflection cannot sample letterbox bars. Cell 34 of optimized V2 specifies clamping and rounding for native 8-bit output. The enlarged 512 × 512 crop is an application display/export product.

## Newly implemented placement

`pipeline/body_detection.py` runs the pretrained MediaPipe Full pose task locally. Joint visibility and presence, limb geometry and person segmentation constrain candidates. Facial chroma samples can corroborate an exposed limb. Candidate selection accounts for available space and tattoo aspect ratio. The confidence field reports the minimum observed joint visibility/presence used for a candidate. It is not a calibrated probability of bare skin. Clothing, unusual light, hair, occlusion and neighboring limbs remain sources of error. [Pose Landmarker documentation](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker/python)

A separate contour heuristic estimates the perimeter background, checks component dominance and elongation, and uses an interior patch for bent cropped limbs. Anatomical identity requires user confirmation in that route. Torso landmarks can provide a candidate for a user-confirmed back. The assisted form records the user's region and boundaries explicitly.

## Newly implemented application layer

The application adds image validation, extraction routing, intermediate caching, GPU/CPU selection, safe checkpoint handling, numerical validation, error recovery, research exports, and the Streamlit workspace. The Studio selects the detected body-part region and fits the TPS grid inside it. For refinement it sends two aligned crops through the pinned six-block V2 generator at step 7,000, one with ink and one with bare skin. The Studio softens the ink side of stroke boundaries, attenuates the local skin colour according to pigment density, and restores a portion of fine skin texture. The smoothed, bounded channel ratio between translated ink and bare skin modulates this blend locally. The displayed full-photo blend and the diagnostic pipeline's raw 256 by 256 model output are distinct products. Reproducing historical paper figures requires their original inputs, placement, checkpoint and rendering settings; these records have not been established here.

Runtime U-Net masks and automatic or assisted placement create a new end-to-end integration. The historical U-Net Dice/IoU and TPS/CycleGAN FID/KID belong to their original evaluations. The tests in this project establish functional behavior for the sampled cases. An independent annotated evaluation is needed to estimate anatomical placement accuracy or generalization.
