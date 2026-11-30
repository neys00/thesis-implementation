"""Validation of legacy research placement records."""
from dataclasses import replace
from pipeline.body_detection import REGIONS

def placement_settings(settings, selection, proposals):
    label = selection.get("region")
    if label not in REGIONS:
        raise ValueError("Choose the body part you can see in the photo.")
    index = selection.get("proposal")
    if index is not None:
        if type(index) is not int or not 0 <= index < len(proposals):
            raise ValueError("Select an outline on this photograph.")
        detected = proposals[index]["label"]
        if detected != label and not (detected == "Unconfirmed limb" and label != "Back"):
            raise ValueError("Select the body part that matches the outline.")
        return replace(settings, region=label, proposal_index=index, assisted=False, x=0, y=0)
    bounds = selection.get("bounds")
    if (
        not isinstance(bounds, list)
        or len(bounds) != 4
        or not all(type(n) is int and 0 <= n <= 100 for n in bounds)
    ):
        raise ValueError("Mark the bare-skin area on the photograph.")
    left, top, right, bottom = bounds
    if right - left < 3 or bottom - top < 3:
        raise ValueError("Draw a slightly wider box around the placement area.")
    return replace(
        settings, region=label, proposal_index=None, assisted=True, bounds=tuple(bounds), x=0, y=0
    )

