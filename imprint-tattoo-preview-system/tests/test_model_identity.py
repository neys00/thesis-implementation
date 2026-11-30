import pytest
from models.model_loader import validate_cycle
from pipeline.orchestrator import SessionCache, process
from dataclasses import replace


def test_wrong_experiment_or_step_rejected():
    with pytest.raises(ValueError, match="experiment identity"):
        validate_cycle(dict(identity={"config": {"run_label": "different"}}, state={"step": 999}))


def test_artwork_threshold_does_not_invalidate_warp(body, design, assisted, monkeypatch):
    from pipeline import orchestrator

    monkeypatch.setattr(orchestrator, "identity", lambda _: "missing")
    cache = SessionCache()
    process(body, design, assisted, cache)
    r = process(body, design, replace(assisted, threshold=0.85), cache)
    assert r.meta["timings"]["Extract foreground"]["reused"]
    assert r.meta["timings"]["Warp tattoo"]["reused"]
