"""Bounded, disposable previews for the public photo grid. Originals stay untouched."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Lock

try:
    from PIL import Image, ImageOps
except ImportError:
    # Existing workers without the optional decoder can still serve originals.
    Image = None

# Avoid decoding several full camera frames at once on a small app worker.
_decode_lock = Lock()


@lru_cache(maxsize=32)
def _preview(path: Path, modified_ns: int, size: int) -> bytes | None:
    with Image.open(path) as photo:
        if (photo.format not in {"JPEG", "PNG", "WEBP"} or photo.width * photo.height > 32_000_000
                or getattr(photo, "is_animated", False) or photo.mode != "RGB"):
            return None
        # Decode JPEGs at a reduced scale when supported. Retain orientation and color.
        photo.draft("RGB", (960, 960))
        photo.thumbnail((960, 960), Image.Resampling.LANCZOS)
        view = ImageOps.exif_transpose(photo)
        output = BytesIO()
        view.save(output, "JPEG", quality=88, icc_profile=photo.info.get("icc_profile"))
        return output.getvalue() if output.tell() < min(size, 450_000) else None


def gallery_preview(path: Path) -> bytes | None:
    if Image is None:
        return None
    try:
        stat = path.stat()
        if stat.st_size < 180_000:
            return None
        with _decode_lock:
            return _preview(path, stat.st_mtime_ns, stat.st_size)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return None
