"""Extract reviewed definitions without executing notebook code. All cell indices are zero-based."""

import argparse
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "original/Thesis_Implementation_Phase2.ipynb"
PIN = "d194c522cce907e160d38a71edb7dc94281f09655a3fd12b09fb0af6e5381357"
SUBSET = ROOT / "original/phase2_definitions.ipynb"
SUBSET_PIN = "45e8736d40cc87192f2759ac19ab40672815baafde65d1c00de41b4e861da79f"
NAMES = {
    16: ("generate_region_control_points",),
    20: ("generate_tattoo_control_points",),
    21: ("parse_polygon_points",),
    22: (
        "parse_cvat_point_string",
        "get_point_guides",
        "scale_points_to_image",
        "scaled_guides",
        "_curve_at_y",
        "_horizontal_curve_x",
        "generate_back_guided_control_points",
    ),
}
MODULE = ROOT / "models/phase2_tps.py"
MANIFEST = ROOT / "original/tps_source.json"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def extract(path):
    raw = path.read_bytes()
    actual = digest(raw)
    if actual not in (PIN, SUBSET_PIN):
        raise ValueError(
            "Notebook SHA-256 differs from the reviewed original. Obtain the linked Phase 2 notebook."
        )
    cells = json.loads(raw)["cells"]
    if actual == SUBSET_PIN:
        cells = {cell["metadata"]["original_cell"]: cell for cell in cells}
    pieces = [
        '"""Verbatim definitions from the reviewed Phase 2 notebook."""',
        "import cv2\nimport numpy as np\nfrom matplotlib.path import Path as PolygonPath",
    ]
    records = []
    for index, names in NAMES.items():
        source = "".join(cells[index]["source"])
        definitions = {n.name: n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}
        for name in names:
            node = definitions[name]
            piece = ast.get_source_segment(source, node)
            pieces.append(piece)
            records.append(dict(cell=index, name=name, sha256=digest(piece.encode())))
    module = ("\n\n\n".join(pieces) + "\n").encode()
    return module, dict(
        notebook_sha256=PIN,
        source_url="https://colab.research.google.com/drive/1JmuyckSMNo5WEqdkxccGOJiOE7uHM7yu",
        module_sha256=digest(module),
        functions=records,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--notebook", type=Path, default=ORIGINAL)
    args = parser.parse_args()
    if not args.notebook.exists() and args.notebook == ORIGINAL:
        args.notebook = SUBSET
    module, record = extract(args.notebook)
    MODULE.write_bytes(module)
    MANIFEST.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Extracted {len(record['functions'])} original definitions.")


if __name__ == "__main__":
    main()
