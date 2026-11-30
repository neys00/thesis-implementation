from dataclasses import dataclass

import cv2
import numpy as np
import torch

from models.model_loader import infer
from pipeline.preprocessing import bbox


@dataclass
class Extraction:
    artwork: np.ndarray
    mask: np.ndarray
    method: str
    device: str
    warning: str | None = None


def plain_mask(rgb):
    # Neutral studio backgrounds only. Require flat borders, and predominantly flat,
    # achromatic interior colors to avoid classifying skin/photos as drawings.
    a = rgb.astype(np.float32)
    edge = np.concatenate((a[0], a[-1], a[:, 0], a[:, -1]))
    base = np.median(edge, axis=0)
    if base.min() < 150 or np.ptp(base) > 18:
        return None
    if np.quantile(abs(edge - base).max(axis=1), 0.97) > 10:
        return None
    delta = abs(a - base).max(axis=2)
    fg = delta > max(15.0, np.quantile(abs(edge - base), 0.99) + 8.0)
    if not fg.any():
        return np.zeros(fg.shape, np.uint8)
    if (delta < 9).mean() < 0.45:
        return None
    _, counts = np.unique((rgb[fg] // 16).reshape(-1, 3), axis=0, return_counts=True)
    flat_palette = counts[np.argsort(counts)[-6:]].sum() / counts.sum() > 0.93
    if (np.ptp(a, axis=2)[fg] > 28).mean() > 0.10 and not flat_palette:
        return None
    # A photographed subject typically has broad continuous tones throughout its interior.
    midtones = (delta[fg] > 25) & (delta[fg] < 170)
    if midtones.mean() > 0.38 and not flat_palette:
        return None
    return fg.astype(np.uint8) * 255


def classify(photo, method):
    rgb = photo.rgb
    actual_method = method
    mask = None
    has_alpha = photo.alpha is not None and np.any(photo.alpha < 16)
    if method == "Alpha" or (method == "Automatic" and has_alpha):
        if not has_alpha:
            raise ValueError(
                "Alpha extraction needs transparent background pixels. Choose Automatic or U-Net."
            )
        mask = (photo.alpha > 4).astype(np.uint8) * 255
        actual_method = "Alpha"
    elif method in ("Plain background", "Automatic"):
        mask = plain_mask(rgb)
        if mask is None and method == "Plain background":
            raise ValueError(
                "The background or foreground is too variable for artwork extraction. Choose U-Net."
            )
        actual_method = "Plain background"
    return ("U-Net", None) if mask is None else (actual_method, mask)


def segment(photo, actual, version):
    tensor = torch.from_numpy(photo.network_rgb.astype(np.float32) / 255).permute(2, 0, 1)
    tensor = (tensor - torch.tensor([0.485, 0.456, 0.406])[:, None, None]) / torch.tensor(
        [0.229, 0.224, 0.225]
    )[:, None, None]
    logits, target, warning = infer("unet", tensor[None], actual, version)
    if tuple(logits.shape) != (1, 1, 512, 512):
        raise ValueError("Unexpected U-Net output dimensions.")
    return logits[0, 0].sigmoid().numpy(), target, warning


def extract(photo, method, threshold, actual, version, route=None, prediction=None):
    rgb = photo.rgb
    actual_method, mask = route if route is not None else classify(photo, method)
    target, warning = "CPU", None
    if mask is None:
        probabilities, target, warning = (
            prediction if prediction is not None else segment(photo, actual, version)
        )
        mask = cv2.resize(
            (probabilities >= threshold).astype(np.uint8) * 255,
            (rgb.shape[1], rgb.shape[0]),
            interpolation=cv2.INTER_NEAREST,
        )
        if mask.any() and probabilities[probabilities >= threshold].mean() < min(
            0.85, threshold + 0.15
        ):
            raise ValueError(
                "U-Net foreground confidence is low. Try a clearer source or review the threshold."
            )
        actual_method = "U-Net"
    bbox(mask)
    if np.count_nonzero(mask) < 12 or np.mean(mask > 0) > 0.96:
        raise ValueError(
            "Extraction has too little foreground or background. Check the method and crop."
        )
    artwork = rgb.copy()
    artwork[mask == 0] = 255
    return Extraction(artwork, mask, actual_method, target, warning)
