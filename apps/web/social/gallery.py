# SPDX-License-Identifier: AGPL-3.0-or-later
"""Photos of cooked dishes on disk: one folder per year and month.

Under ``SNAPCOOK_GALLERY_DIR`` (``<data>/gallery``; on Unraid in the appdata
share with everything else), named so the folder reads well when browsed::

    <gallery>/
    ├── 2026/12/
    │   └── 2026-12-04-lasagne-3f9a1c.jpg   a photo: the day, the recipe, a token
    ├── .small/2026/12/…                    the same, small, for the tiles; made
    │                                       again whenever one is missing
    └── .trash/2026/12/…                    deleted photos, kept for restoring

Every photo is stored as it is shown, never as it was sent: turned upright,
at most 2048 pixels on its long side, as a JPEG, and **without its metadata**.
A phone writes where a photo was taken into it, and these are photos of a
family's kitchen. Only the day it was taken is read out first, to date the log.
The colour profile stays, so a phone's colours stay as they were.
"""

from __future__ import annotations

import os
import shutil
import warnings
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from django.conf import settings
from PIL import ExifTags, Image, ImageOps, UnidentifiedImageError

__all__ = ["Unreadable", "keep", "path_of", "prepare", "root", "small", "trash"]

FULL = 2048
"""The long side of a stored photo, in pixels: sharp on any screen, ~0.5 MB."""
SMALL = 640
"""The short side of a tile's photo: a 160 px tile on a 4x phone screen."""
MAX_PIXELS = 120_000_000
"""What is read at all: a 108-megapixel phone camera, with room."""
_QUALITY = 85
_FORMATS = {"JPEG", "MPO", "PNG", "WEBP", "GIF"}
SMALL_DIR = ".small"
TRASH = ".trash"


class Unreadable(Exception):
    """Not a photo this can store; ``code`` says why, for the reader's message."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Prepared:
    """A photo ready to be kept: upright, small enough, nothing but pixels."""

    image: Image.Image
    icc_profile: bytes | None
    taken_on: date | None
    """The day the camera says it was taken, if it says so believably."""


def root() -> Path:
    return Path(settings.SNAPCOOK_GALLERY_DIR)


def path_of(relative: str) -> Path:
    """A photo's file; never anything outside the gallery, whatever a row says."""
    base = root().resolve()
    path = (base / relative).resolve()
    if not path.is_relative_to(base):
        raise FileNotFoundError(relative)
    return path


def prepare(upload, *, today: date) -> Prepared:
    """Read an uploaded photo into what is kept; raises ``Unreadable``.

    ``today`` bounds the camera's date: a clock set wrong must not file a
    dinner under 2038.
    """
    head = upload.read(16)
    upload.seek(0)
    try:
        with warnings.catch_warnings():
            # Up to MAX_PIXELS is checked below; Pillow's own warning is for
            # programs that check nothing.
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            image = Image.open(upload)
        if image.format not in _FORMATS:
            raise Unreadable("not_a_photo")
        if image.width * image.height > MAX_PIXELS:
            raise Unreadable("too_large")
        taken_on = _taken_on(image, today)
        icc_profile = image.info.get("icc_profile") if image.mode in ("RGB", "RGBA") else None
        # A JPEG decodes at a half, quarter or eighth of its size when that is
        # still at least FULL: far less memory and time for a phone's 12-50 MP.
        image.draft("RGB", (FULL, FULL))
        image = ImageOps.exif_transpose(image)
        image = _rgb(image)
        image.thumbnail((FULL, FULL), Image.Resampling.LANCZOS)
    except Unreadable:
        raise
    except Image.DecompressionBombError as exc:
        raise Unreadable("too_large") from exc
    except UnidentifiedImageError as exc:
        # An iPhone's own format, sent as it is by some Android phones and
        # desktop browsers; an iPhone's browser sends a JPEG instead.
        raise Unreadable("heic" if head[4:8] == b"ftyp" else "not_a_photo") from exc
    except (OSError, ValueError, SyntaxError) as exc:
        raise Unreadable("not_a_photo") from exc  # cut off or damaged
    return Prepared(image=image, icc_profile=icc_profile, taken_on=taken_on)


def keep(prepared: Prepared, *, cooked_on: date, slug: str, token: str) -> str:
    """Write a prepared photo and its tile; returns its path relative to ``root()``."""
    name = f"{cooked_on.isoformat()}-{slug[:48].strip('-') or 'dish'}-{token}.jpg"
    relative = f"{cooked_on:%Y}/{cooked_on:%m}/{name}"
    _write(prepared.image, root() / relative, prepared.icc_profile)
    small(relative)
    return relative


def small(relative: str) -> Path:
    """The tile-sized copy of a photo, made now if it is missing."""
    target = path_of(f"{SMALL_DIR}/{relative}")
    if target.is_file():
        return target
    with Image.open(path_of(relative)) as image:
        icc_profile = image.info.get("icc_profile")
        shortest = min(image.size)
        if shortest > SMALL:
            ratio = SMALL / shortest
            size = (max(1, round(image.width * ratio)), max(1, round(image.height * ratio)))
            image.draft("RGB", size)
            image = image.resize(size, Image.Resampling.LANCZOS)
        _write(image, target, icc_profile)
    return target


def trash(relative: str) -> None:
    """A deleted photo goes aside, never away; its tile is only a copy, so it goes."""
    source = path_of(relative)
    path_of(f"{SMALL_DIR}/{relative}").unlink(missing_ok=True)
    if not source.is_file():
        return
    target, count = path_of(f"{TRASH}/{relative}"), 1
    while target.exists():
        count += 1
        target = target.with_name(f"{Path(relative).stem}.{count}.jpg")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(source, target)


def _write(image: Image.Image, target: Path, icc_profile: bytes | None) -> None:
    """Saved whole or not at all: a reader never gets half a file."""
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(f".{target.name}.part")
    image.save(
        partial, "JPEG", quality=_QUALITY, optimize=True, progressive=True, icc_profile=icc_profile
    )
    os.replace(partial, target)


def _rgb(image: Image.Image) -> Image.Image:
    """Plain RGB; anything see-through is laid on white, as on the page."""
    if image.mode == "RGB":
        return image
    if image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info:
        rgba = image.convert("RGBA")
        flat = Image.new("RGB", rgba.size, "white")
        flat.paste(rgba, mask=rgba.getchannel("A"))
        return flat
    return image.convert("RGB")


_EARLIEST = date(2000, 1, 1)


def _taken_on(image: Image.Image, today: date) -> date | None:
    """The day in the camera's own record, if there is one and it is believable."""
    exif = image.getexif()
    raw = exif.get_ifd(ExifTags.IFD.Exif).get(ExifTags.Base.DateTimeOriginal) or exif.get(
        ExifTags.Base.DateTime
    )
    if not isinstance(raw, str):
        return None
    try:
        taken = datetime.strptime(raw.strip()[:10], "%Y:%m:%d").date()
    except ValueError:
        return None
    # A day's grace: a camera's clock is local, and the server's day is UTC's.
    return taken if _EARLIEST <= taken <= today + timedelta(days=1) else None
