# Windows verification report

## Current Studio

The current Studio uses upload, place and result states. The browser acceptance script checks the responsive layout, editing and original-size download. The refinement compositing test injects a color-cast image and verifies exact pixel identity outside the tattoo mask. The Python suite passed 34 tests with one CUDA-only skip. Edge played the supplied 2.533-second WebM and verified the Studio at 360, 390, 768, 1024, 1280 and 1440 px. Testing the trained replacement generator requires its separately distributed checkpoint.

The following sections record previous releases.

## IMPRINT studio

At the reference size of 1440 × 1167, Edge measured a 56 px navigation bar at (32, 24), with the logo at the left and the navigation links centered at x=720. The three panels begin at y=296. The 560 × 681 editing surface begins at (440, 368). The 44 px footer begins at y=1123 and touches both viewport edges. The layout also rendered without horizontal overflow at widths of 320, 390, 520, 768 and 1920 px.

The Python suite passed 32 tests. The CUDA-only test was skipped on this CPU machine. Edge exercised the upload, placement, rendering, comparison and export flows on both local app addresses. On a real forearm photo the exported ink moved or grew inside the chosen placement when edited. Undo restored the prior export, and zero opacity reproduced the original working photo exactly.

The browser opened a fresh studio with empty inputs, dropped a photo directly on the central canvas, and checked widths of 320, 390, 768, 1024 and 1440 CSS pixels for horizontal overflow. It verified local loading of Afacad Flux, theme persistence after refresh, and theme switching with a rendered tattoo. The browser exercised all three output pairs and moved the comparison divider from the keyboard.

[Empty studio](studio-preview.png) · [Dark mode](studio-dark.png) · [Studio with a rendered tattoo](studio-results.png)

## Reference-guided tattoo studio

Edge exercised the on-photo move, resize, rotate, mirror and zoom controls, the adjustment sliders, and undo, redo and reset. A downloaded PNG changed after moving or mirroring the design. Undo and redo restored the corresponding PNG exactly. At zero opacity, a pixel comparison matched the original working body photograph. The upload tests also exercised manual placement, an automatically detected real forearm, native translation, and full-photo export.

At desktop width the adjustment panel sits immediately left of the photo and the rendering preview immediately right. At 390 CSS pixels the complete editable example photo fits in the first viewport, with a direct link to its sliders. The Python suite passed 32 tests with one CUDA-only skip. [Desktop screenshot](studio-preview.png)

## Upload and placement feedback

On the previous default server, Edge received HTTP 204 for each file, displayed both filenames, and left an uncertain placement at “Review inputs” with the original photograph visible. In the previous alternate build, a design-only upload still displayed “Awaiting images”.

After updating both local servers, Edge submitted the two files in separate interactions, confirmed the missing-input messages, and rendered a tattooed photograph on each address. The default-address test also replaced a damaged image, checked that the body uploader stayed mounted when the design arrived, followed the placement link in the same session, confirmed an outline, and drew a new area. A pixel comparison of the downloaded composite placed the changed ink inside the drawn bounds. A real arm photograph produced a tattoo automatically, with a 12 × 20 pixel footprint before resizing. The full tattooed photo remained visible in the first 390 × 844 viewport.

The Python suite passed 32 tests. The CUDA-only test was skipped on this CPU machine. Tests used generated uploads and the local research arm photograph.

## Placement and responsive workspace update

The updated unit and integration suite passed 31 tests, with zero failures and one CUDA-only skip on this machine. The earlier release measurements are retained below for traceability.

The updated build was checked in local Edge. Confirming a detected outline and drawing a rectangle both produced a downloadable full photograph; a pixel comparison located the changed ink inside the selected rectangle. On the original arm research photograph the default ink footprint measured 12 × 20 pixels. The Enlarge tattoo control increased it to 14 × 28 pixels in the downloaded composite. The browser also exercised native translation, matched comparison, metadata, research ZIP, and reset. The 13 photo scenario expectations were rerun successfully. Expanded regression coverage includes picking a specific one of two same-labeled forearms, manual placement with no detected region, and zero visible ink.

At 390 × 844 the result canvas heading moved from y=2,418 to y=144. The full body photograph now begins at y=226. Edge measurements also covered widths of 768, 1,024 and 1,440 CSS pixels. This verifies browser layout and functionality. Physical device, screen-reader and participant testing are proposed in the [UX review](ux_audit.md).

Executed on 30 November 2026, Singapore time, with 64-bit Python 3.11.9. The environment used PyTorch 2.7.1 CPU, OpenCV Contrib 4.10.0.84, NumPy 1.26.4 and MediaPipe 0.10.21. The OS reported Intel UHD Graphics. PyTorch reported CUDA unavailable.

## Automated tests

`python -m pytest -q -ra` completed with **28 passed, 0 failed and 1 skipped**. The final run took 9.20 seconds. The skipped test requires actual CUDA forward passes. Fourteen Matplotlib/Pyparsing dependency deprecation warnings were recorded. `python -m pip check` reported no broken requirements.

The tests cover decoded format, corrupt data, pixel caps, EXIF rotation, letterboxing, alpha polarity, disconnected lines and holes, conservative plain extraction, an empty tattoo, contour confirmation, missing pose weights, safe TPS extraction, control grids, clipped inverse TPS alignment, multiplicative compositing, binary crop framing, reflection and zero padding, normalization and denormalization, checkpoint failures, strict CPU inference, independent session caches, adjustment reuse, research export, TPS preservation after a missing CycleGAN checkpoint, and Streamlit's startup and evaluation table.

## Actual model compatibility

| Asset | Verified behavior |
|---|---|
| U-Net | Original hash, epoch 18, strict parameter load, finite CPU logits of shape 1 × 1 × 512 × 512. Also used on an original tattoo photograph in the pipeline. |
| CycleGAN | Expected SHA-256, canonical experiment identity, preprocessing identity, step 7,000 and strict stripped `G_A2B` parameters. A real forward produced finite 1 × 3 × 256 × 256 output. |
| Pose Landmarker Full | Original task hash, local CPU initialization and detection. A blank input yielded zero poses. Research photographs produced measured landmark visibility/presence and segmentation when the detector found a pose. |

Setup was executed against the project-only Python environment. It checked the installed wheels, weights, source extraction and model compatibility. The launch script served the actual app on 127.0.0.1. Machine measurements and file identities are in the [compatibility report](compatibility_report.json).

## End-to-end cases

`scripts/verify_photo_cases.py` executed **13 cases** including real research photographs, deterministic artwork and explicit rejection controls. Seven produced both previews, two preserved TPS with a crop warning, and four stopped before placement or generation. All 13 final outcomes matched their recorded expectations.

| Input or adjustment | Observed outcome |
|---|---|
| Arm photograph with transparent PNG | Automatic forearm placement, alpha extraction, TPS and native translation |
| Same arm with white-background design | Plain-background extraction, TPS and native translation |
| Fine strokes on a small forearm at default scale | TPS remained available. Too few mask pixels survived the original framing threshold for translation. |
| Cropped arm before anatomical confirmation | Held for confirmation |
| Confirmed cropped forearm with fine strokes at default scale | TPS remained available. Native crop lacked sufficient foreground. |
| Same crop after increasing size | TPS and native translation |
| Leg photograph with complex tattoo photograph | U-Net extraction and user-confirmed lower-leg bounds produced both outputs |
| Back photograph and line design | User-confirmed back bounds, bounded guide proxies and both outputs |
| Real tattoo photograph with explicit U-Net extraction | Actual U-Net, automatic pose placement and both outputs |
| Rotated cropped forearm and disconnected fine lines | Confirmed contour and increased size produced both outputs |
| Deliberately reduced-contrast variation of a real tattoo | U-Net returned empty foreground. Processing stopped. |
| Uniform synthetic body input | Held for a usable placement region |
| Empty white artwork | Empty foreground detected |

The cropped-arm and back checks used confirmation as recorded. The procedural design and blank-body checks test control flow, coordinates and image operations. No per-image FID, KID, Dice, IoU or anatomical-accuracy estimate was calculated. Trial inputs, devices, actual timings, settings, proposals and warnings are recorded in the [case log](photo_checks.json). Original photographs were read locally and excluded from the source package.

## Browser and corrections

The app was launched with `run.ps1`, reached through the loopback health endpoint, and exercised in headless Microsoft Edge. Two in-memory synthetic files were uploaded through the actual widgets. The test confirmed the forearm, applied the form, switched to matched comparison, downloaded a native 256 × 256 PNG and session JSON, and checked the historical table and a 1024-pixel-wide viewport. The initial and comparison screens were inspected. The browser test is in `scripts/verify_browser.py`.

Three integration defects surfaced during verification. The first dependency resolution selected PyArrow 26, which failed at runtime with NumPy 1.26 despite a successful pip dependency check. Pinning PyArrow 17 restored the research table. A bent-arm contour initially put the global bounding-box center outside the photographed limb. The cropped-contour path now selects a continuous interior patch before original grid fitting. Repeated real-input runs confirmed placement while retaining the original small-foreground rejection. The end-to-end download check also found an archive-buffer variable overwritten when original uploads were included. The corrected archive passed both the regression test and the browser download test.

## Source distribution

The source ZIP was unpacked in a fresh temporary directory. The output-free subset regenerated the ten original TPS functions. With the same installed dependencies and no model binaries in that directory, 25 tests passed and four skipped (two checkpoint forwards, the checkpoint-dependent completed pipeline, and CUDA). The archive excludes the local runtime, virtual environment, training data, private photographs and model binaries.

## Scope of evidence

CPU model loading, inference, browser interaction and the listed examples were exercised on this Windows machine. NVIDIA execution remains unverified. These limited functional checks provide no population estimate of placement accuracy, sensitivity to skin tone or illumination, or comparative realism. The historical thesis metrics remain separate from these runtime observations.
