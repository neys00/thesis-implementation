"""Only pinned local research assets are eligible for model loading."""

import hashlib
import json
import os
import pickle
import threading
from functools import lru_cache

import torch
from streamlit import cache_resource

from models.cyclegan import Generator
from models.unet import UNet
from pipeline.settings import CONFIG, ROOT

# Unrestricted deserialization is allowed only for this exact original V2 training archive.
TRUSTED_CYCLE = "36fd226f3340a451f8d41be5eb7295969100bbe38a7c4a230b75bbba9c0b731a"
WEIGHTS = ROOT / "weights"
LOCK = threading.RLock()


@lru_cache(maxsize=12)
def file_hash(path, size, modified_ns, created_ns):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def identity(name):
    path = WEIGHTS / CONFIG["models"][name]["file"]
    if not path.is_file():
        return "missing"
    s = path.stat()
    return file_hash(path, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def device():
    return (
        "cuda"
        if torch.cuda.is_available() and os.getenv("INK_DEVICE", "auto").lower() != "cpu"
        else "cpu"
    )


def check_file(name, actual):
    path = WEIGHTS / CONFIG["models"][name]["file"]
    if actual == "missing":
        raise ValueError(
            f"Missing {path.name}. Run `python scripts/download_weights.py` from the application directory."
        )
    if actual != CONFIG["models"][name]["sha256"]:
        raise ValueError(f"Incorrect SHA-256 for {path.name}. Restore the original file in weights/.")
    return path


def validate_cycle(payload):
    ident = payload["identity"]
    config = ident["config"]
    encoded = json.dumps(ident, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    experiment = f"cyclegan_{config['run_label']}_{hashlib.sha256(encoded).hexdigest()[:16]}"
    if experiment != CONFIG["experiment"] or payload["state"]["step"] != 7000:
        raise ValueError(
            "CycleGAN checkpoint experiment identity or training step differs from the selected run."
        )
    expected = dict(
        ngf=32,
        residual_blocks=6,
        upsampling="nearest_resize_conv",
        image_size=256,
        preprocess_id=CONFIG["preprocess_id"],
    )
    if any(config.get(key) != val for key, val in expected.items()):
        raise ValueError("CycleGAN architecture or preprocessing configuration mismatch.")
    return {
        k.removeprefix("G_A2B."): v
        for k, v in payload["state"]["models"].items()
        if k.startswith("G_A2B.")
    }


@cache_resource(show_spinner=False, max_entries=6)
def load_model(name, actual, target, implementation):
    path = check_file(name, actual)
    if name == "pose":
        import mediapipe as mp

        vision = mp.tasks.vision
        options = vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(path)),
            running_mode=vision.RunningMode.IMAGE,
            num_poses=2,
            output_segmentation_masks=True,
        )
        return vision.PoseLandmarker.create_from_options(options)
    # Verify and deserialize from the same open file. The training checkpoint includes NumPy RNG state.
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != actual:
            raise ValueError(f"{path.name} changed while loading. Retry.")
        stream.seek(0)
        try:
            payload = torch.load(stream, map_location="cpu", weights_only=True)
        except pickle.UnpicklingError:
            if name != "cyclegan" or actual != TRUSTED_CYCLE:
                raise
            stream.seek(0)
            payload = torch.load(stream, map_location="cpu", weights_only=False)
    if name == "unet":
        if payload["epoch"] != 18:
            raise ValueError("The U-Net checkpoint must be from epoch 18.")
        model, state = UNet(), payload["model_state_dict"]
    else:
        state = validate_cycle(payload)
        model = Generator(32, 6, "nearest_resize_conv")
    model.load_state_dict(state, strict=True)
    del payload, state
    return model.requires_grad_(False).eval().to(target)


def infer(name, tensor, actual, implementation, requested=None):
    target = requested or device()

    def forward(on):
        model = load_model(name, actual, on, implementation)
        with torch.inference_mode(), torch.autocast("cuda", enabled=on=="cuda"):
            result = model(tensor.to(on)).float().cpu()
        if not torch.isfinite(result).all():
            raise ValueError(f"{name} returned non-finite values.")
        return result

    with LOCK:
        try:
            return forward(target), target, None
        except torch.OutOfMemoryError:
            if target != "cuda":
                raise
        torch.cuda.empty_cache()
        return forward("cpu"), "cpu", f"{name} exceeded CUDA memory. Inference completed on CPU."
