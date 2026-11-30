"""Run an actual pipeline on explicit local files, optionally zip::member references."""

import argparse
import json
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline.orchestrator import SessionCache, process
from pipeline.settings import Adjustments


def read_image(ref):
    path, sep, member = ref.partition("::")
    if sep:
        with ZipFile(path) as archive:
            entry = archive.getinfo(member)
            if entry.file_size > 16 * 1024**2:
                raise ValueError("Image exceeds the input size limit.")
            return archive.read(entry)
    return Path(path).read_bytes()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("body")
    ap.add_argument("tattoo")
    ap.add_argument(
        "--region",
        default="Automatic",
        choices=["Automatic", "Upper arm", "Forearm", "Thigh", "Lower leg", "Back"],
    )
    ap.add_argument("--bounds", type=int, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    ap.add_argument(
        "--method", default="Automatic", choices=["Automatic", "Alpha", "Plain background", "U-Net"]
    )
    ap.add_argument(
        "--output", type=Path, help="Optional explicit destination for diagnostic ZIP including images"
    )
    args = ap.parse_args()
    opts = dict(region=args.region, method=args.method)
    if args.bounds:
        opts.update(bounds=tuple(args.bounds), assisted=True)
    r = process(read_image(args.body), read_image(args.tattoo), Adjustments(**opts), SessionCache())
    print(json.dumps(r.meta, indent=2))
    if args.output:
        from ui.exports import archive

        args.output.write_bytes(archive(r))
    sys.exit(int("CycleGAN native" not in r.images))
