from dataclasses import replace
from io import BytesIO
from zipfile import ZipFile
import json

import pytest

from models.model_loader import identity
from pipeline.orchestrator import SessionCache, process
from ui.exports import archive


def test_missing_cycle_tps_survives(body, design, assisted, monkeypatch):
    from pipeline import orchestrator

    monkeypatch.setattr(orchestrator, "identity", lambda name: "missing")
    events = []
    displayed = []

    def display(image):
        events.append("Display placement")
        displayed.append(image)

    r = process(body, design, assisted, SessionCache(), progress=events.append, on_composite=display)
    assert r.images["TPS preview"].shape == (512, 512, 3)
    assert displayed[0] is r.images["TPS preview"]
    assert events.index("Display placement") < events.index("Translate appearance")
    assert "CycleGAN native" not in r.images
    assert "Missing checkpoint_step_000007000.pt" in r.meta["errors"][-1]["message"]
    with ZipFile(BytesIO(archive(r, {"body": body,"tattoo": design}))) as z:
        assert "tps_preview.png" in z.namelist()
        assert json.loads(z.read("session.json"))["assisted"]
        assert z.read("inputs/body.png") == body and z.read("inputs/tattoo.png") == design


def test_empty_files_report_which_inputs_need_replacing(assisted):
    result = process(b"", b"", assisted, SessionCache())
    assert [issue["stage"] for issue in result.meta["errors"]] == ["Body photograph", "Tattoo extraction"]
    assert all("nonempty image" in issue["message"] for issue in result.meta["errors"])


def test_completed_and_reuse(body, design, assisted):
    if identity("cyclegan") == "missing":
        pytest.skip("Original CycleGAN unavailable")
    cache = SessionCache()
    r = process(body, design, assisted, cache)
    assert not r.meta["errors"], r.meta["errors"]
    assert r.images["CycleGAN native"].shape == (256, 256, 3)
    assert r.images["CycleGAN display"].shape == (512, 512, 3)
    changed = process(body, design, replace(assisted, ink=0.5), cache)
    timings = changed.meta["timings"]
    assert (
        timings["Detect placement"]["reused"]
        and timings["Extract foreground"]["reused"]
        and timings["Warp tattoo"]["reused"]
    )
    assert not timings["Translate appearance"]["reused"]
    moved = process(body, design, replace(assisted, x=2), cache)
    assert (
        moved.meta["timings"]["Extract foreground"]["reused"]
        and not moved.meta["timings"]["Warp tattoo"]["reused"]
    )
    again = process(body, design, replace(assisted, x=2), cache)
    assert all(v["reused"] for v in again.meta["timings"].values())
    cache.regenerate()
    regenerated = process(body, design, assisted, cache)
    assert (
        regenerated.meta["timings"]["Extract foreground"]["reused"]
        and not regenerated.meta["timings"]["Warp tattoo"]["reused"]
    )


def test_session_isolation_and_hash_invalidation():
    c = SessionCache()

    def run(cache, key):
        times = {}
        cache.run("s", key, lambda: 1, lambda _: None, times)
        return times["s"]["reused"]

    assert not run(c, ("input", "hash1"))
    assert run(c, ("input", "hash1"))
    assert not run(c, ("input", "hash2"))
    assert not run(SessionCache(), ("input", "hash2"))
