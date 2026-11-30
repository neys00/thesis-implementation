import io
import json
import zipfile

from PIL import Image


def png(array):
    data = io.BytesIO()
    Image.fromarray(array).save(data, format="PNG")
    return data.getvalue()


def metadata(result):
    return json.dumps(result.meta, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")


def archive(result, originals=None):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("session.json", metadata(result))
        for name, im in result.images.items():
            z.writestr(name.lower().replace(" ", "_") + ".png", png(im))
        for role, original_bytes in (originals or {}).items():
            if original_bytes and role in result.meta["inputs"]:
                extension = result.meta["inputs"][role]["format"].lower()
                z.writestr(f"inputs/{role}.{extension}", original_bytes)
    return data.getvalue()
