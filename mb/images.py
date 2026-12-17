"""Preview images: shrink before storing, so a run's thumbnails stay small in the database."""
from __future__ import annotations

import io
from pathlib import PurePath

from PIL import Image

MAX_SIDE = 640


def shrink(data: bytes, max_side: int = MAX_SIDE, quality: int = 80) -> bytes:
    """Any image -> JPEG no larger than max_side. Raises OSError if data is not an image."""
    with Image.open(io.BytesIO(data)) as im:
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=quality, optimize=True)
        return out.getvalue()


def media_key(path: str | None) -> str | None:
    """Files-table key for a thumb_path saved as a local file path by older versions
    ('/home/x/data/media/1/ad_9.jpg' -> 'media/1/ad_9.jpg'). URLs and keys come back unchanged."""
    if not path or "://" in path:
        return path
    parts = PurePath(path).parts
    if "media" not in parts:
        return path
    rest = parts[parts.index("media"):]
    return path if ".." in rest else "/".join(rest)
