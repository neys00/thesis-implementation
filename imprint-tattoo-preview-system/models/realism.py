"""Inference architecture used by the linked TPS-to-real sample notebook."""

from pipeline.settings import CONFIG, ROOT
import torch
from torch import nn
from streamlit import cache_resource

from models.model_loader import LOCK, device

CHECKPOINT = ROOT / "weights" / CONFIG["studio_refinement"]["file"]


class ResidualBlock(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv_block = nn.Sequential(
            nn.ReflectionPad2d(1),
            nn.Conv2d(256, 256, 3),
            nn.InstanceNorm2d(256),
            nn.ReLU(True),
            nn.ReflectionPad2d(1),
            nn.Conv2d(256, 256, 3),
            nn.InstanceNorm2d(256),
        )

    def forward(self, x):
        return x + self.conv_block(x)


class RealismGenerator(nn.Module):
    def __init__(self):
        super().__init__()
        layers = [
            nn.ReflectionPad2d(3),
            nn.Conv2d(3, 64, 7),
            nn.InstanceNorm2d(64),
            nn.ReLU(True),
        ]
        for n in (64, 128):
            layers.extend(
                [nn.Conv2d(n, n * 2, 3, 2, 1), nn.InstanceNorm2d(n * 2), nn.ReLU(True)]
            )
        layers.extend(ResidualBlock() for _ in range(9))
        for n in (256, 128):
            layers.extend(
                [
                    nn.ConvTranspose2d(n, n // 2, 3, 2, 1, output_padding=1),
                    nn.InstanceNorm2d(n // 2),
                    nn.ReLU(True),
                ]
            )
        self.model = nn.Sequential(
            *layers, nn.ReflectionPad2d(3), nn.Conv2d(64, 3, 7), nn.Tanh()
        )

    def forward(self, x):
        return self.model(x)


def revision():
    for path in (CHECKPOINT, CHECKPOINT.with_name("state_last.pt")):
        if path.is_file():
            return f"{path.name}:{path.stat().st_mtime_ns}"
    return None


@cache_resource(show_spinner=False)
def generator(version, target):
    if not version:
        raise FileNotFoundError(
            "Refinement requires weights/G_A_TPS_to_real.pth from the linked notebook."
        )
    model = RealismGenerator()
    filename = version.split(":", 1)[0]
    state = torch.load(CHECKPOINT.with_name(filename), weights_only=True, map_location="cpu")
    if filename == "state_last.pt":
        state = state["G_A"]
    model.load_state_dict(state, strict=True)
    return model.eval().requires_grad_(False).to(target)


def forward(tensor, version):
    target = device()
    with LOCK, torch.inference_mode(), torch.autocast("cuda", enabled=target == "cuda"):
        out = generator(version, target)(tensor.to(target)).float().cpu()
    if not torch.isfinite(out).all():
        raise ValueError("Refinement returned invalid pixels.")
    return out
