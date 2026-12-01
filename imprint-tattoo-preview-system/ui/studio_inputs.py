from hashlib import sha256
from html import escape
from pathlib import Path
import streamlit as st
from pipeline.studio_render import prepare, workers, suggestion, artwork
from ui.studio_media import uri

s = st.session_state


def invalidate():
    job = s.pop("job", None)
    if job:
        job[0].cancel()
    for key in ("rendered", "export", "issue", "confirmed_placement", "placed"):
        s.pop(key, None)
    s.step = "place" if s.body and s.design else "upload"


def assign(role, name, data):
    key = sha256(data).hexdigest()
    photo = prepare(key, name.lower().endswith(".svg"), data)
    s[role] = dict(name=name, data=data, hash=key, photo=photo)
    task = "suggest" if role == "body" else "extract"
    s[task] = workers().submit(suggestion if role == "body" else artwork, key, photo)
    s[task + "_seen"] = False
    if role == "body":
        s.part = None
    invalidate()


def remove(role):
    s[role] = None
    s[role + "_rev"] += 1
    task = "suggest" if role == "body" else "extract"
    future = s.pop(task, None)
    if future:
        future.cancel()
    if role == "body":
        s.part = None
    invalidate()


def changed(role, key):
    f = s.get(key)
    if f:
        try:
            assign(role, f.name, f.getvalue())
        except Exception as exc:
            s.issue = str(exc)
    s[role + "_rev"] += 1


def example():
    for role in ("body", "design"):
        assign(
            role,
            role + ".png",
            (Path(__file__).parent / "samples" / (role + ".png")).read_bytes(),
        )
        s[role + "_rev"] += 1


def choose(part):
    if s.body and s.part != part:
        s.part = part
        invalidate()


def picker(role):
    item = s[role]
    body = role == "body"
    st.html(
        '<div class="field-label">'
        + ("Body photo" if body else "Tattoo design")
        + "</div>"
    )
    with st.container(key=role + "_card"):
        if not body and not (s.body and s.part):
            message = "Choose a body part first" if s.body else "Add a body photo first"
            st.html(f'<div class="locked-design">{message}</div>')
            return
        if item:
            photo = item["photo"]
            w, h = photo.oriented_size
            slot = st.empty()

            def receipt():
                badge = "✓ Uploaded" if body else "Extracting…"
                if not body and s.extract.done():
                    badge = (
                        "Extraction failed" if s.extract.exception() else "✓ Extracted"
                    )
                badge_class = ' class="extracting"' if badge.startswith("Extracting") else ""
                filename = escape(item["name"])
                slot.html(
                    f'<div class="receipt"><div class="receipt-thumb"><img src="{uri(photo.rgb, True)}" alt=""></div>'
                    f'<div class="receipt-details"><b title="{filename}">{filename}</b>'
                    f'<small>{len(item["data"]) / 1048576:.2f} MB · <wbr>{w}×{h}</small>'
                    f'<span{badge_class} role="status">{badge}</span></div></div>'
                )

            receipt()
            if body:
                with st.container(key="parts", horizontal=True):
                    for part in ("Arm", "Leg", "Back"):
                        st.button(
                            part,
                            key="part_" + part,
                            type="primary" if s.part == part else "secondary",
                            disabled=s.part == part,
                            on_click=choose,
                            args=(part,),
                        )
                if not s.part:
                    prompt = st.empty()

                    def show_suggestion():
                        future = s.suggest
                        hint = (
                            future.result()
                            if future.done() and not future.exception()
                            else None
                        )
                        prompt.caption(
                            f"Suggested body part: {hint}"
                            if hint
                            else ""
                        )

                    pending = not s.suggest.done()
                    show_suggestion()
                    if pending:
                        shown = [False]

                        @st.fragment(run_every=0.5)
                        def finish_suggestion():
                            if not shown[0] and s.suggest.done():
                                shown[0] = True
                                show_suggestion()

                        finish_suggestion()
                else:
                    st.caption(f"Selected body part · {s.part}")
        if item:
            with st.container(key=role + "_actions", horizontal=True):
                upload_control(role, replace=True)
                remove_label = "Remove body photo" if body else "Remove tattoo design"
                st.button(
                    remove_label, key="remove_" + role, help=remove_label,
                    on_click=remove, args=(role,),
                )
        else:
            upload_control(role, replace=False)


def upload_control(role, replace):
    body = role == "body"
    key = f"{role}_file_{s[role + '_rev']}"
    with st.container(key=role + "_picker"):
        if replace:
            label = "Replace"
            st.html('<div class="replace-face">Replace</div>')
        else:
            label = "Drop a photo or browse" if body else "Drop a tattoo design or browse"
            helper = "JPG, PNG or WebP · up to 16 MB" if body else "PNG, JPG or SVG · artwork extracted automatically"
            icon = '<img src="/app/static/panel-icons/camera.png" alt="" width="18" height="16">' if body else "↑"
            st.html(f'<div class="picker-face"><i aria-hidden="true">{icon}</i><strong>{label}</strong><small>{helper}</small></div>')
        st.file_uploader(
            label,
            type=["png", "jpg", "jpeg", "webp"] + ([] if body else ["svg"]),
            key=key,
            label_visibility="collapsed",
            on_change=changed,
            args=(role, key),
        )
