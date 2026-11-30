"""Reproduce the recorded trials using specified local research archives; writes JSON only."""

import argparse
import io
import json
import sys
from dataclasses import replace
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline.orchestrator import SessionCache, process
from pipeline.settings import Adjustments


def from_archive(path, stem):
    with ZipFile(path) as archive:
        for name in archive.namelist():
            if Path(name).stem == stem and name.lower().endswith(".jpg"):
                return archive.read(name)
    raise ValueError(f"Missing research image {stem} in {path.name}.")


def png(image):
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def artwork(mode, fine=False):
    background = "white" if mode == "RGB" else (0, 0, 0, 0)
    image = Image.new(mode, (200, 260) if fine else (180, 180), background)
    pen = ImageDraw.Draw(image)
    if fine:
        for i in range(4):
            pen.ellipse(
                (15 + i * 12, 15 + i * 18, 180 - i * 12, 230 - i * 18), outline="black", width=4
            )
        pen.line([(2, 60), (14, 76), (3, 90)], fill="black", width=4)
    else:
        pen.polygon([(28, 140), (47, 68), (142, 22), (111, 112)], fill="black")
        pen.line((38, 134, 126, 44), fill=background, width=9)
    return png(image)


def cases(folder):
    arms = folder / "human_body_parts arm-20260215T024024Z-3-001.zip"
    legs = folder / "legs-20260214T215157Z-3-001.zip"
    arm = from_archive(arms, "EIG10C6EGJE5")
    cropped = from_archive(arms, "O1D2JD2K4LRD")
    leg = from_archive(legs, "U6AZP28UY3M3")
    tattoo = from_archive(folder / "implementation-phase1.zip", "100005")
    back = (folder / "bodypart_back.jpg").read_bytes()
    default = Adjustments()
    fine = artwork("RGBA", True)
    rotated = png(Image.open(io.BytesIO(cropped)).transpose(Image.Transpose.ROTATE_90))
    low = png(ImageEnhance.Contrast(Image.open(io.BytesIO(tattoo))).enhance(0.025))
    return [
        ("Arm photograph and transparent PNG", arm, artwork("RGBA"), default, "both"),
        ("Arm photograph and white-background artwork", arm, artwork("RGB"), default, "both"),
        ("Small forearm and very thin artwork at default size", arm, fine, default, "TPS only"),
        ("Cropped forearm before confirmation", cropped, fine, default, "hold"),
        (
            "Confirmed cropped forearm with thin lines at default size",
            cropped,
            fine,
            replace(default, region="Forearm"),
            "TPS only",
        ),
        (
            "Confirmed cropped forearm after increasing size",
            cropped,
            fine,
            replace(default, region="Forearm", size=0.8),
            "both",
        ),
        (
            "Leg photograph and complex tattoo photograph",
            leg,
            tattoo,
            replace(default, region="Lower leg", assisted=True, bounds=(48, 55, 54, 64), size=0.85),
            "both",
        ),
        (
            "Back photograph with confirmed bare-skin boundaries",
            back,
            fine,
            replace(default, region="Back", assisted=True, bounds=(43, 22, 76, 78), size=0.65),
            "both",
        ),
        ("Real tattoo photograph through U-Net", arm, tattoo, replace(default, method="U-Net"), "both"),
        (
            "Rotated cropped forearm with disconnected lines",
            rotated,
            fine,
            replace(default, region="Forearm", size=0.8),
            "both",
        ),
        (
            "Low contrast variation of a tattoo photograph",
            arm,
            low,
            replace(default, method="U-Net"),
            "hold",
        ),
        ("Unsupported blank body", png(Image.new("RGB", (240, 300), "gray")), fine, default, "hold"),
        ("Empty artwork", arm, png(Image.new("RGB", (120, 120), "white")), default, "hold"),
    ]


def verify(folder):
    rows = []
    for title, body, tattoo, settings, expected in cases(folder):
        result = process(body, tattoo, settings, SessionCache())
        meta = result.meta
        actual = (
            "both"
            if "CycleGAN native" in result.images
            else "TPS only"
            if "TPS preview" in result.images
            else "hold"
        )
        row = dict(
            case=title,
            expected=expected,
            actual=actual,
            status="passed" if actual == expected else "failed",
            extraction=meta.get("extraction"),
            selected_region=meta.get("region"),
            placement=meta.get("placement"),
        )
        for key in (
            "settings",
            "assisted",
            "devices",
            "inputs",
            "input_sha256",
            "warnings",
            "errors",
            "elapsed_this_run_s",
            "proposals",
        ):
            if key in meta:
                row[key] = meta[key]
        rows.append(row)
        print(f"{row['status']:6} {title} -> {actual}", flush=True)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset_directory", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    rows = verify(args.asset_directory)
    if args.report:
        args.report.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    sys.exit(int(any(r["status"] == "failed" for r in rows)))
