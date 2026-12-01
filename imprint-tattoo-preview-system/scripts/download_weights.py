"""Explicit setup-time downloads. Never called from the application."""

import hashlib
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline.settings import CONFIG

LINKS = {
    "unet": "https://drive.usercontent.google.com/download?id=1SUfG5AWvsC9LwmWfbpxlcZCFNrjpYrZ-&export=download&confirm=t",
    "cyclegan": "https://drive.usercontent.google.com/download?id=1On5AnEC7wUlrbikvKlCYON7ZQcKMEzNi&export=download&confirm=t",
    "pose": "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task",
}


def download(name, url):
    spec = CONFIG["models"][name]
    dest = ROOT / "weights" / spec["file"]
    dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        with dest.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != spec["sha256"]:
                raise ValueError(
                    f"Existing file has an unexpected hash. Inspect {dest} before replacing it."
                )
        print(f"Verified {dest.name}")
        return
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=dest.parent, suffix=".partial", delete=False) as output:
            tmp = Path(output.name)
            h = hashlib.sha256()
            with urllib.request.urlopen(url, timeout=90) as source:
                if "text/html" in source.headers.get("Content-Type", ""):
                    raise ValueError(
                        "The download returned a web page instead of model bytes. Check the checkpoint link and access, then retry."
                    )
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    h.update(block)
                    output.write(block)
        if h.hexdigest() != spec["sha256"]:
            raise ValueError("Downloaded bytes failed the original SHA-256 check.")
        tmp.rename(dest)
        print(f"Verified and installed {dest.name}")
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    failures = []
    for name, url in LINKS.items():
        try:
            download(name, url)
        except (OSError, ValueError) as exc:
            failures.append(f"{CONFIG['models'][name]['file']} -> weights/: {exc}")
    if failures:
        sys.exit("\n".join(failures))
