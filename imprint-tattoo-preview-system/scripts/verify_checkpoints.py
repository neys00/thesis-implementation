import argparse
import json
import platform
import sys
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import torch
from models.model_loader import device, identity, infer, load_model
from pipeline.settings import CONFIG, implementation_id


def verify():
    report = dict(
        python=platform.python_version(),
        platform=platform.platform(),
        cuda_available=torch.cuda.is_available(),
        torch_cuda_build=torch.version.cuda,
        device=device(),
        models={},
        packages={
            p: version(p)
            for p in (
                "torch",
                "streamlit",
                "mediapipe",
                "numpy",
                "opencv-contrib-python",
                "Pillow",
                "matplotlib",
                "PyYAML",
                "pytest",
                "pyarrow",
                "jax",
                "jaxlib",
            )
        },
    )
    for name, spec in CONFIG["models"].items():
        start = perf_counter()
        row = dict(file=spec["file"], sha256=identity(name), expected_sha256=spec["sha256"])
        report["models"][name] = row
        try:
            if name == "pose":
                import mediapipe as mp

                model = load_model(name, row["sha256"], "cpu", implementation_id())
                result = model.detect(
                    mp.Image(image_format=mp.ImageFormat.SRGB, data=np.zeros((512, 512, 3), np.uint8))
                )
                row.update(device="cpu", poses_on_blank=len(result.pose_landmarks))
            else:
                size = spec["size"]
                shape = (1, 1 if name == "unet" else 3, size, size)
                out, used, warning = infer(
                    name, torch.zeros(1, 3, size, size), row["sha256"], implementation_id()
                )
                if tuple(out.shape) != shape:
                    raise ValueError(f"Incorrect output shape {tuple(out.shape)}.")
                row.update(
                    device=used,
                    output_shape=list(out.shape),
                    finite=bool(torch.isfinite(out).all()),
                    strict_load=True,
                    warning=warning,
                )
                if name == "unet":
                    row["epoch"] = 18
                else:
                    row.update(
                        step=7000,
                        experiment=CONFIG["experiment"],
                        generator="G_A2B",
                        preprocess_id=CONFIG["preprocess_id"],
                    )
            row["status"] = "passed"
        except Exception as exc:
            row.update(status="failed", error=str(exc))
        row["seconds"] = round(perf_counter() - start, 4)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = verify()
    output = json.dumps(report, indent=2)
    if args.report:
        args.report.write_text(output + "\n", encoding="utf-8")
    print(output)
    sys.exit(int(any(v["status"] != "passed" for v in report["models"].values())))
