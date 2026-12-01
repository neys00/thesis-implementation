# IMPRINT. Tattoo preview system

IMPRINT is a local Streamlit application for extracting tattoo artwork, placing it on a body-part photograph, and comparing a geometric composite with a CycleGAN-assisted blend.

## What the Studio runs

The user-facing Studio is implemented by `imprint-tattoo-preview-system/app.py` and `pipeline/studio_render.py`. When a matching arm, leg, or back contour contains the confirmed tattoo footprint, the Studio constrains its TPS grid and ink mask to that region. If the requested footprint exceeds the detected contour or the crop has no matching contour, it uses the confirmed position, scale, and rotation within the photo bounds. The Studio labels this fallback "Photo placement".

The Studio uses the pinned CycleGAN V2 checkpoint in `config.yaml` (`checkpoint_step_000007000.pt`, step 7,000; SHA-256 `36fd226f3340a451f8d41be5eb7295969100bbe38a7c4a230b75bbba9c0b731a`). The application translates both the placed composite and its matching bare-skin crop, then applies a bounded color correction to the original-resolution TPS composite. The visible “CycleGAN-assisted blend” is therefore a post-processed full-photo result, not the generator's raw 256 × 256 output. The alternate `G_A_TPS_to_real.pth` / `state_last.pt` path is not used.

`pipeline/orchestrator.py` is a separate research/diagnostic pipeline and is not the execution path for the Studio UI. Tests for it are retained alongside tests for the actual Studio path.

The repository does not establish which exact inference and post-processing produced historical thesis figures. The current Studio behavior is described here and in the [implementation provenance](imprint-tattoo-preview-system/original/implementation_provenance.md); do not attribute its output to paper figures without the corresponding experiment records.

## Setup

Python 3.11 (64-bit) is required. Model weights are downloaded locally and verified against the SHA-256 values in `imprint-tattoo-preview-system/config.yaml`.

### Windows

From the repository root, in PowerShell:

```powershell
cd imprint-tattoo-preview-system
.\setup.ps1 -DownloadWeights
.\run.ps1
```

### macOS and Linux

From the repository root:

```sh
cd imprint-tattoo-preview-system
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts/download_weights.py
python scripts/prepare_tps.py
python scripts/verify_environment.py
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open `http://127.0.0.1:8501`. To stop the local server, press Ctrl+C in its terminal.

The download script retrieves these required assets and rejects files whose SHA-256 differs from the configuration:

| Model | Checkpoint | Source |
| --- | --- | --- |
| U-Net | `best_unet.pth` | [Google Drive](https://drive.google.com/file/d/1SUfG5AWvsC9LwmWfbpxlcZCFNrjpYrZ-/view) |
| CycleGAN V2 | `checkpoint_step_000007000.pt` | [Google Drive](https://drive.google.com/file/d/1On5AnEC7wUlrbikvKlCYON7ZQcKMEzNi/view) |
| MediaPipe pose | `pose_landmarker_full.task` | [MediaPipe model storage](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task) |

If a Google Drive download is unavailable to your account, grant access to the linked file and rerun `python scripts/download_weights.py`; the application does not silently substitute another checkpoint.

## Streamlit Community Cloud

Select the repository branch containing these changes, set the entry point to `imprint-tattoo-preview-system/cloud_app.py`, and choose Python 3.11 in Advanced settings. The first session downloads the three model files and verifies their SHA-256 hashes. The model hosts must allow downloads from the Cloud worker.

## Tests

Run the focused suite from `imprint-tattoo-preview-system` using the project environment:

```sh
python -m pytest -q
```

The trained-model tests skip when the corresponding local checkpoint is absent; the remaining tests cover validation and synthetic inputs without requiring inference.
