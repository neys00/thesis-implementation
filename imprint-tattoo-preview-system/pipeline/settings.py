from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))


# Include deployment code in intermediate and model cache identities.
def implementation_id():
    h = sha256()
    for p in [
        ROOT / "config.yaml",
        *sorted((ROOT / "models").glob("*.py")),
        *sorted((ROOT / "pipeline").glob("*.py")),
    ]:
        h.update(p.read_bytes())
    return h.hexdigest()


@dataclass(frozen=True)
class Adjustments:
    method: str = "Automatic"
    threshold: float = 0.5
    size: float = 0.38
    rotation: int = 0
    x: int = 0
    y: int = 0
    ink: float = 0.95
    region: str = "Automatic"
    assisted: bool = False
    bounds: tuple = (20, 15, 80, 85)
    proposal_index: int | None = None
    mirrored: bool = False
