"""The Studio submits a draft to inference only on Generate."""

import base64
from queue import SimpleQueue
from uuid import uuid4
import streamlit as st

st.set_page_config(
    page_title="IMPRINT. Tattoo preview studio",
    layout="wide",
    initial_sidebar_state="collapsed",
)
from ui.styles import theme_css
from ui.studio import heading, footer, WORDMARK
from ui.studio_media import live, uri

s = st.session_state
for key, value in dict(
    session=uuid4().hex,
    step="upload",
    dark_mode=st.query_params.get("theme") == "dark",
    body_rev=0,
    design_rev=0,
    part=None,
    body=None,
    design=None,
).items():
    s.setdefault(key, value)
st.html(theme_css(s.dark_mode))
if not s.get("opened"):
    with st.container(key="intro"):
        if live(role="intro", wordmark=WORDMARK, replay=s.get("replay_intro", False), key="ink-intro", default=None):
            s.pop("replay_intro", None)
            s.opened = True
            st.rerun()
    st.stop()

page = st.query_params.get("page", "studio")
if page == "research":
    from ui.research import research_page

    heading(active="research", include_masthead=False)
    research_page(dark=s.dark_mode, key="research-page", default=None)
    footer()
    st.stop()

if page == "about":
    from ui.about import about_page

    heading(active="about", include_masthead=False)
    event = about_page(dark=s.dark_mode, key="about-page", default=None)
    footer()
    if (
        event
        and event.get("action") == "navigate"
        and event.get("page") == "studio"
        and event.get("id") != s.get("last_page_navigation")
    ):
        s.last_page_navigation = event["id"]
        st.query_params["page"] = "studio"
        st.rerun()
    st.stop()

from pipeline.studio_render import workers, cropped_art, generate, full_export, placed_composite
from ui.studio_inputs import picker, invalidate
from ui.studio_media import comparison_slider

pool = workers()
heading(active="studio")


@st.fragment(run_every=0.5 if s.get("job") else None)
def activity():
    finished = False
    job = s.get("job")
    if job:
        if job[0].done():
            try:
                s.rendered = job[0].result()
                s.step = "result"
            except Exception as exc:
                s.issue = str(exc)
            s.pop("job")
            finished = True
        else:
            while not job[1].empty():
                s.progress_text = job[1].get()
            st.caption(s.progress_text)
    if finished:
        st.rerun()


@st.fragment(run_every=0.4)
def await_extraction(future):
    if s.get("extract") is future and future.done():
        st.rerun()


def workspace():
    body, design = s.body, s.design
    pair = "/".join(i["hash"] if i else "-" for i in (body, design))
    job = s.get("job")
    output = s.get("rendered")
    confirmed = s.get("confirmed_placement")
    comparison_ready = bool(confirmed or output)
    pending_art = bool(design and not s.extract.done())
    extracted = bool(design and not pending_art and not s.extract.exception())
    can_place = bool(body and s.part and extracted and s.step == "place")
    with st.container(key="studio_grid"):
        with st.container(key="images_panel"):
            st.header("Your images")
            picker("body")
            picker("design")
        common = dict(
            session=s.session,
            pair=pair,
            placing=can_place,
            edit=bool(can_place and not job and not confirmed),
            w=body["photo"].oriented_size[0] if body else 0,
            h=body["photo"].oriented_size[1] if body else 0,
        )
        with st.container(key="canvas_panel"):
            stage = "Preview ready" if output else "Generating" if job else "Placement confirmed" if confirmed else "Extracting" if pending_art else "Replace design" if design and not extracted else "Choose body part" if body and not s.part else "Ready" if can_place else "Awaiting tattoo" if body else "Empty"
            raw = uri(body["photo"].rgb, display_photo=True) if body else ""
            art = uri(cropped_art(s.extract.result())) if extracted and s.part else ""
            if output:
                raw = uri(output[0].get("Refined", output[0]["TPS"]))
            elif confirmed:
                original, _, (left, top, right, bottom), composite = s.placed
                placed_images = {
                    "Original": original[top:bottom, left:right],
                    "TPS": composite[top:bottom, left:right],
                }
                raw = uri(placed_images["TPS"])
                common["placing"] = False
            with st.container(key="placement_surface"):
                decision = live(role="canvas", stage=stage, photo=raw, art=art, part=s.part, **common, key="surface", default=None)
            from html import escape
            filename = escape(body["name"]) if body else "No file loaded"
            if confirmed and not output and not job:
                with st.container(key="confirmed_footer", horizontal=True):
                    st.html(f'<div class="confirmed-file"><strong>{escape(s.part)}{" / Photo placement" if s.placed[1].info.get("placement_method") == "Photo placement" else ""}</strong><span>{filename}</span></div>')
                    st.button("Edit placement", key="edit_confirmed", on_click=invalidate)
            else:
                st.html(f'<div class="surface-foot"><span>{filename}</span></div>')
            with st.container(key="adjust_slot"):
                live(role="controls", confirmed=bool(confirmed), **common, key="sliders", default=None)
            if can_place and not job and not confirmed:
                if (decision and decision.get("action") == "confirm" and decision.get("pair") == pair
                        and decision["id"] != s.get("last_confirmation") and s.part):
                    s.last_confirmation = decision["id"]
                    draft = decision["placement"]
                    params = tuple(float(draft[k]) for k in ("x","y","size","angle","opacity"))
                    try:
                        with st.spinner("Applying TPS to the confirmed placement…"):
                            s.placed = placed_composite(body["hash"], design["hash"], s.part, params, body["photo"], s.extract.result())
                        s.confirmed_placement = draft
                        s.pop("issue", None)
                    except (ValueError, RuntimeError, OSError) as exc:
                        s.issue = str(exc)
                    st.rerun()
        with st.container(key="right_panel"):
            with st.container(key="results_slot"):
                st.header("Results")
                mode = st.radio(
                    "Comparison", ["Side by side", "Slider"], horizontal=True,
                    index=1 if comparison_ready else 0,
                    key="comparison_mode", label_visibility="collapsed", width="stretch",
                    disabled=not comparison_ready,
                )
                viewer = st.container(key="result_viewer")
                if not comparison_ready:
                    hint = "Awaiting images" if not body or not design else "Awaiting preview"
                    with viewer:
                        st.html('<div class="result-slots">' + ''.join(f'<figure><div><i class="panel-icon image-icon" aria-hidden="true"></i>{hint}</div><figcaption>{label}</figcaption></figure>' for label in ("Composite<br>(warped)",                         "CycleGAN-assisted<br>blend")) + '</div>')
                activity()
                if s.get("issue"):
                    st.error(s.issue)
                elif design and s.extract.done() and s.extract.exception():
                    st.error(str(s.extract.exception()))
                choice = "TPS"
                if output:
                    imgs, mask, warn, geometry = output
                    if warn:
                        st.caption(warn)
                    names = list(imgs)
                    choice = st.radio(
                        "Download",
                        names[1:],
                        index=len(names) - 2,
                        key="output_choice",
                        format_func={"TPS": "Composite", "Refined": "CycleGAN-assisted blend"}.get,
                    )
                if comparison_ready:
                    images = imgs if output else placed_images
                    reference = "TPS" if choice == "Refined" else "Original"
                    labels = {"Original": "Original photo", "TPS": "Composite (Warped)", "Refined": "CycleGAN-assisted blend"}
                    with viewer:
                        comparison_slider(
                            first=uri(images[reference]), second=uri(images[choice]),
                            left=labels[reference], right=labels[choice], mode=mode,
                            storage=pair, dark=s.dark_mode, key="wipe-" + pair, default=None,
                        )
            with st.container(key="primary_action"):
                link = s.get("export", {})
                event = live(
                    role="action",
                    dark=s.dark_mode,
                    step=s.step,
                    enabled=bool(confirmed and s.part and not job or output),
                    phase="running" if job else s.get("issue", "idle"),
                    choice=choice,
                    link=link.get("uri"),
                    download_id=link.get("id"),
                    **common,
                    key="action",
                    default=None,
                )
                if (
                    event
                    and event.get("pair") == pair
                    and s.get("last_event") != event["id"]
                ):
                    s.last_event = event["id"]
                    if (
                        event["action"] == "generate"
                        and confirmed and s.step == "place"
                        and s.part
                        and not job
                    ):
                        d = confirmed
                        params = tuple(
                            float(d[k]) for k in ("x", "y", "size", "angle", "opacity")
                        )
                        if not all(
                            lo <= v <= hi
                            for v, (lo, hi) in zip(
                                params,
                                [(0, 1), (0, 1), (0.08, 0.95), (-180, 180), (0, 1)],
                            )
                        ):
                            s.issue = "Placement is outside the supported range."
                        else:
                            updates = SimpleQueue()
                            s.progress_text = "Preparing artwork"
                            s.pop("issue", None)
                            s.job = (
                                pool.submit(
                                    generate,
                                    body["hash"],
                                    design["hash"],
                                    s.part,
                                    params,
                                    body["photo"],
                                    s.extract,
                                    updates.put,
                                    prepared=s.placed,
                                ),
                                updates,
                            )
                        st.rerun()
                    if event["action"] == "edit" and output:
                        invalidate()
                        st.rerun()
                    if event["action"] == "download" and output:
                        data = full_export(
                            body["data"], imgs, mask, choice, geometry
                        )
                        s.export = dict(
                            id=event["id"],
                            uri="data:image/png;base64,"
                            + base64.b64encode(data).decode(),
                        )
                        st.rerun()
            if not output:
                if not job and not s.get("issue"):
                    st.caption("Add both images to continue." if not body else "Add a tattoo design to continue." if not design else "Choose a body part." if not s.part else "Ready to generate." if confirmed else "Confirm the tattoo placement in the studio.")
                st.html('<fieldset class="download-idle" disabled><legend>Download <i class="panel-icon lock-icon" aria-hidden="true"></i></legend><label><input type="radio" checked disabled> Composite</label><label><input type="radio" disabled> Refined</label><div><button disabled><i class="panel-icon download-icon" aria-hidden="true"></i> Download</button><button class="idle-edit" disabled aria-label="Edit placement" title="Edit placement"></button></div></fieldset>')

    if pending_art and body and s.part:
        await_extraction(s.extract)


workspace()
footer()
