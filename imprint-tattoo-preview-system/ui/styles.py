from pathlib import Path

STYLESHEET = Path(__file__).resolve().parents[1] / "static" / "imprint.css"


def theme_css(dark):
    palette = (
        """
    --page:#171716; --panel:#222320; --input:#292a27; --text:#f4f2eb; --muted:#c0c0b5;
    --edge:#4f5049; --track:#41433b; --soft:#34352f; --neutral:#31322e;
    --idle-action:#424b28; --idle-text:#d0d5ba; color-scheme:dark;
    """
        if dark
        else """
    --page:#eeebe4; --panel:#f7f5ee; --input:#fff; --text:#0c0c0d; --muted:#605f59;
    --edge:#dcd9d1; --track:#e0ddd5; --soft:#eeece5; --neutral:#d7d4ce;
    --idle-action:#edfaa7; --idle-text:#63694b; color-scheme:light;
    """
    )
    return "<style>:root{--ink:#0c0c0d;" + palette + "}" + STYLESHEET.with_name("studio-tokens.css").read_text(encoding="utf-8") + STYLESHEET.read_text(encoding="utf-8") + STYLESHEET.with_name("studio.css").read_text(encoding="utf-8") + "</style>"
