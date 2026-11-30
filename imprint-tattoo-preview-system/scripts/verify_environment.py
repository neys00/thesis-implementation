import importlib.metadata as md
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def check():
    import cv2
    import mediapipe
    import numpy as np
    import pyarrow as pa
    import torch

    if sys.version_info[:2] != (3, 11) or sys.maxsize <= 2**32:
        raise RuntimeError("Use 64-bit Python 3.11.")
    variants = {
        d.metadata["Name"].lower()
        for d in md.distributions()
        if d.metadata["Name"].lower().startswith("opencv-")
    }
    if variants != {"opencv-contrib-python"} or md.version("opencv-contrib-python") != "4.10.0.84":
        raise RuntimeError(
            f"Create a clean environment with opencv-contrib-python==4.10.0.84. Found {sorted(variants)}."
        )
    cv2.createThinPlateSplineShapeTransformer()
    pa.array(np.array([0], np.uint8))
    print(
        f"Python {platform.python_version()} | OpenCV {cv2.__version__} | MediaPipe {mediapipe.__version__} | PyArrow {pa.__version__} | PyTorch {torch.__version__} | CUDA {torch.cuda.is_available()}"
    )
    from pipeline.settings import CONFIG

    for s in CONFIG["models"].values():
        p = ROOT / "weights" / s["file"]
        print(f"{p.name}: {p.stat().st_size if p.exists() else 'missing'} bytes")


if __name__ == "__main__":
    check()
