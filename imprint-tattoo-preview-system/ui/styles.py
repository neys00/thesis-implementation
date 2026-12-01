from pathlib import Path

STYLESHEET = Path(__file__).resolve().parents[1] / "static" / "imprint.css"
TOKENS = STYLESHEET.with_name("studio-tokens.css")


def theme_css(dark):
    mode = "dark" if dark else "light"
    palette = f"""
        color-scheme:{mode};
        --page:var(--page-{mode}); --panel:var(--panel-{mode});
        --input:var(--input-{mode}); --text:var(--text-{mode});
        --muted:var(--muted-{mode}); --edge:var(--edge-{mode});
        --track:var(--track-{mode}); --soft:var(--soft-{mode});
        --neutral:var(--neutral-{mode}); --idle-action:var(--idle-action-{mode});
        --idle-text:var(--idle-text-{mode}); --strong-panel:var(--strong-panel-{mode});
    """
    return (
        "<style>"
        + TOKENS.read_text(encoding="utf-8")
        + f":root{{{palette}}}"
        + STYLESHEET.read_text(encoding="utf-8")
        + STYLESHEET.with_name("studio.css").read_text(encoding="utf-8")
        + "</style>"
    )
