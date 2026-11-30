"""Exercise the live Streamlit app with actual uploads and browser pointer events."""

import sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", args=["--disable-gpu"])
    page = browser.new_page(
        viewport={"width": 1440, "height": 1000}, accept_downloads=True
    )
    page.set_default_timeout(30000)
    for file in (ROOT / "design").glob("*.svg"):
        page.goto(file.as_uri())
        page.locator("svg").screenshot(
            path=str(ROOT / ".bootstrap" / (file.stem + ".png"))
        )
    page.goto(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8501")
    intro = page.frame_locator(".st-key-intro iframe").locator("video")
    intro.wait_for(state="visible",timeout=90000)
    page.wait_for_function("!document.documentElement.classList.contains('imprint-introducing')")
    page.reload()
    page.get_by_role("heading", name="Your images").wait_for(timeout=90000)

    def component(key):
        return page.locator(".st-key-" + key).frame_locator('iframe[data-testid="stCustomComponentV1"]')

    action = component("primary_action").get_by_role("button")
    expect(action).to_be_disabled()
    expect(intro).to_be_hidden()
    for w in [360, 390, 768, 1024, 1280, 1920, 1440]:
        page.set_viewport_size({"width": w, "height": 920})
        page.wait_for_timeout(100)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), w
        if w in (390,768,1440):
            height = page.locator('[data-testid="stMain"]').evaluate("el=>el.scrollHeight")
            page.set_viewport_size({"width": w, "height": height})
            page.screenshot(path=str(ROOT / "reports" / f"studio-{w}.png"))
        print("width", w, "ok", flush=True)
    page.locator(".st-key-body_picker input[type=file]").set_input_files(
        str(ROOT / "ui/samples/body.png")
    )
    page.locator(".st-key-design_picker input[type=file]").set_input_files(
        str(ROOT / "ui/samples/design.png")
    )
    expect(page.get_by_text("design.png", exact=True)).to_have_count(1, timeout=30000)
    expect(action).to_be_disabled()
    page.get_by_role("button", name="Arm", exact=True).click()
    confirmation = component("placement_surface").get_by_role("button", name="Confirm placement")
    expect(confirmation).to_be_disabled()
    page.get_by_role("button", name="Confirm photo shows arm").click()
    expect(confirmation).to_be_enabled(timeout=30000)
    expect(action).to_be_disabled()
    surface = component("placement_surface")
    surface.get_by_role("button",name="Zoom in",exact=True).click()
    expect(surface.locator("#zoom")).to_have_text("125%")
    surface.locator("#zoom").click()
    expect(surface.locator("#zoom")).to_have_text("100%")
    surface.locator("#full").click()
    assert surface.locator("#surface").evaluate("el=>document.fullscreenElement===el")
    surface.locator("#full").click()
    slider = component("adjust_slot").locator("#opacity")
    slider.focus()
    slider.press("ArrowLeft")
    surface.get_by_role("button", name="Undo last edit").click()
    expect(slider).to_have_value("0.95")
    x_field = component("adjust_slot").locator("#x")
    x_field.fill("520")
    x_field.press("Tab")
    for width in (390, 1280):
        page.set_viewport_size({"width": width, "height": 920})
        expect(x_field).to_have_value("520")
    surface.get_by_role("button", name="Undo last edit").click()
    expect(x_field).to_have_value("512")
    x_field.fill("520")
    x_field.press("Tab")
    confirmation.click()
    expect(action).to_be_enabled(timeout=30000)
    study_model = page.get_by_role("checkbox", name="Use study CycleGAN", exact=False)
    if study_model.count():
        study_model.check()
    expect(slider).to_be_disabled()
    expect(x_field).to_have_value("520")
    page.get_by_role("button", name="Edit placement").click()
    expect(action).to_be_disabled()
    expect(slider).to_be_enabled()
    expect(x_field).to_have_value("520")
    confirmation.click()
    expect(action).to_be_enabled(timeout=30000)
    action.click()
    page.get_by_role("button", name="Adjust placement").wait_for(timeout=120000)
    expect(action).to_have_text("Download PNG")
    expect(page.get_by_role("radio", name="Refined (CycleGAN)")).to_have_count(1)
    page.screenshot(path=str(ROOT / "reports/studio-results.png"),full_page=True)
    with page.expect_download() as dl:
        action.click()
    with Image.open(dl.value.path()) as im:
        assert im.size == (1024, 1024)
    page.get_by_role("button", name="Slider", exact=True).click()
    page.get_by_role("button", name="Adjust placement").click()
    expect(action).to_have_text("Generate preview")
    expect(page.locator("[data-testid=stException]")).to_have_count(0)
    print(
        "Uploads, body-part confirmation, client adjustment, undo, generation, full-size export and edit return passed."
    )
