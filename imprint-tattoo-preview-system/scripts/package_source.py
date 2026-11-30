"""Allowlisted portable source archive, including output-free Phase 2 source cells."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def package():
    dest = ROOT.parent / (ROOT.name+"-source.zip")
    files = [
        ROOT / p
        for p in (
            "README.md",
            "app.py",
            "config.yaml",
            "requirements.txt",
            "setup.ps1",
            "run.ps1",
            ".gitignore",
            ".gitattributes",
            ".streamlit/config.toml",
            "original/phase2_definitions.ipynb",
            "original/tps_source.json",
            "original/implementation_provenance.md",
            "ui/live_studio/index.html",
            "ui/live_studio/intro-emblem.svg",
            "static/studio.css",
            "ui/samples/body.png",
            "ui/samples/design.png",
            "ui/comparison_editor/index.html",
            "static/AfacadFlux.ttf",
            "static/AfacadFlux-OFL.txt",
            "static/imprint-mark.png",
            "static/wordmark.svg",
            "static/imprint.css",
        )
    ]
    files.extend(sorted((ROOT / "static/panel-icons").glob("*.png")))
    for directory in ("models", "pipeline", "scripts", "tests", "ui"):
        files.extend(sorted((ROOT / directory).glob("*.py")))
    with ZipFile(dest, "w", compression=ZIP_DEFLATED) as z:
        z.writestr(ROOT.name + "/weights/", "")
        for p in files:
            z.write(p, ROOT.name + "/" + p.relative_to(ROOT).as_posix())
    with ZipFile(dest) as z:
        assert z.testzip() is None
    print(f"{dest} ({len(files)} files plus weights directory, {dest.stat().st_size} bytes)")


if __name__ == "__main__":
    package()
