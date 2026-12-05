from pathlib import Path

STYLESHEET = Path(__file__).resolve().parents[1] / "static" / "imprint.css"
TOKENS = STYLESHEET.with_name("studio-tokens.css")


def theme_css(dark):
    mode = "dark" if dark else "light"
    return (
        f'<style data-imprint-theme="{mode}">'
        + TOKENS.read_text(encoding="utf-8")
        + STYLESHEET.read_text(encoding="utf-8")
        + STYLESHEET.with_name("studio.css").read_text(encoding="utf-8")
        + "</style>"
    )
