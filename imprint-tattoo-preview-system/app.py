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
from ui.studio import heading, footer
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
        if live(role="intro", replay=s.get("replay_intro", False), key="intro-video", default=None):
            s.pop("replay_intro", None)
            s.opened = True
            st.rerun()
    st.stop()

from pipeline.studio_render import workers, cropped_art, generate, full_export, placed_composite, revision
from ui.studio_inputs import picker, invalidate
from ui.studio_media import comparison_slider

pool = workers()
heading()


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
            st.status(s.progress_text, state="running", expanded=False)
    if finished:
        st.rerun()


def workspace():
    body, design = s.body, s.design
    pair = "/".join(i["hash"] if i else "-" for i in (body, design))
    job = s.get("job")
    output = s.get("rendered")
    confirmed = s.get("confirmed_placement")
    with st.container(key="studio_grid"):
        with st.container(key="images_panel"):
            st.header("Your images")
            picker("body")
            picker("design")
        common = dict(
            session=s.session,
            pair=pair,
            placing=bool(body and design and s.step == "place"),
            edit=bool(body and design and s.step == "place" and not job and not confirmed),
            w=body["photo"].oriented_size[0] if body else 0,
            h=body["photo"].oriented_size[1] if body else 0,
        )
        with st.container(key="canvas_panel"):
            stage = "Preview ready" if output else "Generating" if job else "Placement confirmed" if confirmed else "Ready" if body and design else "Awaiting tattoo" if body else "Empty"
            if confirmed and not output and not job:
                st.html('<div class="confirmed-heading"><h2>Placement studio</h2><span role="status">✓ Placement confirmed</span></div>')
            else:
                st.html(f'<div class="studio-stage studio-heading"><h2>Placement studio</h2><strong role="status">{stage}</strong></div>')
            raw = uri(body["photo"].rgb) if body else ""
            pending_art = bool(design and not s.extract.done())
            art = uri(design["photo"].rgb) if design else ""
            if design and not pending_art and not s.extract.exception():
                art = uri(cropped_art(s.extract.result()))
            if output:
                raw = uri(output[0].get("Refined", output[0]["TPS"]))
            elif confirmed:
                _, _, (left, top, right, bottom), full = s.placed
                raw = uri(full[top:bottom, left:right])
                common["placing"] = False
            with st.container(key="placement_surface"):
                decision = live(role="canvas", photo=raw, art=art, part=s.part, **common, key="surface", default=None)
            from html import escape
            filename = escape(body["name"]) if body else "No file loaded"
            if confirmed and not output and not job:
                with st.container(key="confirmed_footer", horizontal=True):
                    st.html(f'<div class="confirmed-file"><strong>{escape(s.part)}</strong><span>{filename}</span></div>')
                    st.button("Edit placement", key="edit_confirmed", on_click=invalidate)
            else:
                if body:
                    st.html(f'<div class="surface-foot"><span>{filename}</span></div>')
            if pending_art:
                import json

                target = st.empty()
                delivered = [False]

                @st.fragment(run_every=0.5)
                def finish_art():
                    if delivered[0] or not s.extract.done():
                        return
                    delivered[0] = True
                    if s.extract.exception():
                        target.caption(str(s.extract.exception()))
                    else:
                        address = json.dumps(
                            "imprint/" + s.session + "/" + pair + "/art"
                        )
                        content = json.dumps(uri(cropped_art(s.extract.result())))
                        with target.container():
                            st.components.v1.html(
                                f"<script>const c=new BroadcastChannel({address});const push=()=>c.postMessage({content});c.onmessage=e=>{{if(e.data===null)push()}};push()</script>",
                                height=0,
                            )

                finish_art()
            with st.container(key="adjust_slot"):
                live(role="controls", confirmed=bool(confirmed), **common, key="sliders", default=None)
            if body and design and s.step == "place" and not job and not confirmed:
                if (decision and decision.get("action") == "confirm" and decision.get("pair") == pair
                        and decision["id"] != s.get("last_confirmation") and s.part):
                    s.last_confirmation = decision["id"]
                    draft = decision["placement"]
                    params = tuple(float(draft[k]) for k in ("x","y","size","angle","opacity"))
                    try:
                        with st.spinner("Applying TPS to the confirmed placement…"):
                            s.placed = placed_composite(body["hash"], design["hash"], s.part, params, body["photo"], s.extract.result())
                        s.confirmed_placement = draft
                    except (ValueError, RuntimeError, OSError) as exc:
                        s.issue = str(exc)
                    st.rerun()
        with st.container(key="right_panel"):
            with st.container(key="results_slot"):
                st.header("Results")
                study_generator = False
                if confirmed and not revision() and not output:
                    study_generator = st.checkbox("Use study CycleGAN (7,000-step checkpoint)", value=True, key="use_study_generator",
                        help="The replacement TPS-to-real weights are unavailable. The installed study generator is selected. Clear this option for TPS only.")
                if not output:
                    hint = "Awaiting images" if not body or not design else "Generating…" if job else "Awaiting preview"
                    st.html('<div class="compare-idle"><b>Side by side</b><span>Slider</span></div><div class="result-slots">' + ''.join(f'<figure><div><i class="panel-icon image-icon" aria-hidden="true"></i>{hint}</div><figcaption>{label}</figcaption></figure>' for label in ("Composite<br>(warped)", "Refined<br>(CycleGAN)")) + '</div>')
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
                    labels = {"Original": "Original photo", "TPS": "Composite (Warped)", "Refined": "Refined (CycleGAN)"}
                    choice = st.radio(
                        "Download output",
                        names[1:],
                        index=len(names) - 2,
                        key="output_choice",
                        format_func=labels.get,
                    )
                    reference = st.selectbox(
                        "Compare against",
                        [n for n in names if n != choice],
                        key="comparison_reference",
                        index=1 if choice == "Refined" and len(names) > 2 else 0,
                        format_func=labels.get,
                    )
                    mode = (
                        st.segmented_control(
                            "Comparison",
                            ["Side by side", "Slider"],
                            default="Side by side",
                            label_visibility="collapsed",
                        )
                        or "Side by side"
                    )
                    if mode == "Slider":
                        comparison_slider(
                            first=uri(imgs[reference]),
                            second=uri(imgs[choice]),
                            left=reference,
                            right=choice,
                            storage=pair,
                            dark=s.dark_mode,
                            key="wipe-" + pair,
                            default=None,
                        )
                    else:
                        st.html(
                            '<div class="studio-pair">'
                            + "".join(
                                f'<figure><img src="{uri(imgs[n])}" alt="{labels[n]}"><figcaption>{labels[n]}</figcaption></figure>'
                                for n in [reference, choice]
                            )
                            + "</div>"
                        )
                    st.button("Adjust placement", on_click=invalidate)
            with st.container(key="primary_action"):
                link = s.get("export", {})
                event = live(
                    role="action",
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
                                    study_generator,
                                    s.placed,
                                ),
                                updates,
                            )
                        st.rerun()
                    if event["action"] == "download" and output:
                        data = full_export(
                            body["data"], design, imgs, mask, choice, geometry
                        )
                        s.export = dict(
                            id=event["id"],
                            uri="data:image/png;base64,"
                            + base64.b64encode(data).decode(),
                        )
                        st.rerun()
            if not output:
                if not job and not s.get("issue"):
                    st.caption("Add both images to continue." if not body else "Add a tattoo design to continue." if not design else "Confirm the body part." if not s.part else "Ready to generate." if confirmed else "Confirm the tattoo placement in the studio.")
                st.html('<fieldset class="download-idle" disabled><legend>Download <i class="panel-icon lock-icon" aria-hidden="true"></i></legend><label><input type="radio" checked disabled> Composite</label><label><input type="radio" disabled> Refined</label><div><button disabled><i class="panel-icon download-icon" aria-hidden="true"></i> Download</button><span>PNG <i class="panel-icon chevron-icon" aria-hidden="true"></i></span></div></fieldset>')


workspace()
with st.container(key="research_panel"):
    with st.container(key="research_section"):
        st.html('<span id="research"></span>')
        st.markdown(
            "**Research** · U-Net extraction, thin-plate spline placement and mask-limited CycleGAN refinement. "
            "[TPS-to-real notebook](https://colab.research.google.com/drive/1C42TupBHuGhjacDJWMa680EKp2cJ5b6o)"
        )
    with st.container(key="about_section"):
        st.html('<span id="about"></span>')
        st.write(
            "IMPRINT previews tattoo placement on your own photograph. Processing runs on this computer."
        )
footer()
