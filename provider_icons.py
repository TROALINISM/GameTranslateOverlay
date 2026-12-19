"""Icons of the translation services. Bundled with the app; nothing is downloaded at run time."""
from functools import lru_cache
import os

from PIL import Image

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "providers")
SAME_AS = {"google_alt": "google"}


@lru_cache(maxsize=128)
def provider_icon(engine_id, size=48):
    """Square RGBA image, `size` pixels wide, or None if there is no usable icon.

    The image is cached and shared: call .copy() before drawing on it.
    """
    path = os.path.join(FOLDER, SAME_AS.get(engine_id, engine_id) + ".png")
    try:
        with Image.open(path) as im:
            return im.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    except OSError:
        return None
