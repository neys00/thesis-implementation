# IMPRINT. Tattoo preview system

IMPRINT is a local Streamlit application for extracting tattoo artwork, placing it on a body-part photograph, and comparing a geometric composite with a CycleGAN-assisted blend.

## Entry points

| Use | Path from the repository root |
| --- | --- |
| Streamlit Community Cloud main file | `imprint-tattoo-preview-system/cloud_app.py` |
| Local Streamlit application | `imprint-tattoo-preview-system/app.py` |

The cloud entry point downloads and verifies the model weights on startup, then runs the same Studio as the local entry point.

## Authors and adviser

| Role | Name |
| --- | --- |
| Author | JYRENEAH ANGEL |
| Author | NICOLE GRACE L. JOLIGON |
| Thesis Adviser | CHRISTINE D. BANDALAN, M. Eng. |

## How the preview works

1. Upload a body photo, select Arm, Leg or Back, and add a tattoo design. The Studio extracts the ink using transparency, background separation or U-Net segmentation.
2. Position, scale and rotate the tattoo. On confirmation, thin-plate spline (TPS) warping uses a 7 × 7 control grid. When the detected region cannot accommodate the chosen footprint, **Photo placement** preserves the requested size within the photograph.
3. Generate a preview and compare the TPS composite with the **CycleGAN-assisted blend**. The Studio translates aligned inked and bare-skin crops using the pinned V2 generator at step 7,000, then blends the ink with the original skin texture. Either result can be downloaded as a PNG.

The Studio render path lives in [studio_render.py](imprint-tattoo-preview-system/pipeline/studio_render.py). The [research pipeline](imprint-tattoo-preview-system/pipeline/orchestrator.py) provides separate diagnostics. Model identities and hashes are recorded in [config.yaml](imprint-tattoo-preview-system/config.yaml). See the [implementation provenance](imprint-tattoo-preview-system/original/implementation_provenance.md) for the relationship to the original experiments and the limits of historical figure reproduction.

## Interface colors

[Studio design tokens](imprint-tattoo-preview-system/static/studio-tokens.css) define the palette used by the Streamlit shell and its embedded components.

| Role | Light theme | Dark theme |
| --- | --- | --- |
| Page / panel | Warm paper / ivory | Charcoal / graphite |
| Text / secondary text | Ink / warm gray | Ivory / pale gray |
| Selected links and focus rings | Olive | Lime |
| Navigation bar | Ink with lime selection | Paper with olive selection |
| Primary actions | Lime fill with ink lettering | Lime fill with ink lettering |

Use `--page`, `--panel`, `--text`, and `--muted` for content. Use `--accent-ink` for interactive text, `--focus-outline` for keyboard focus, and `--chrome-accent` for the selected page on the navigation bar. The footer and preview canvas use fixed dark surfaces in both themes. When changing the native light-theme defaults, synchronize the two Streamlit configuration files with the tokens.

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
python -m pip install -r requirements-test.txt
python -m pytest -q
```

The trained-model tests skip when the corresponding local checkpoint is absent; the remaining tests cover validation and synthetic inputs without requiring inference.
