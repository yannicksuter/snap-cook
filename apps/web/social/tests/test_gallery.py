# SPDX-License-Identifier: AGPL-3.0-or-later
"""A photo is stored as it is shown: upright, smaller, and without where it was taken."""

from __future__ import annotations

from datetime import date
from io import BytesIO

import pytest
from PIL import ExifTags, Image

from social import gallery

TODAY = date(2026, 12, 4)


def phone_photo(
    size=(4000, 3000),
    *,
    taken: str | None = "2026:11:28 19:42:10",
    orientation: int | None = None,
    fmt: str = "JPEG",
    mode: str = "RGB",
) -> BytesIO:
    """A photo as a phone sends it: a date, a place, and which way is up."""
    image = Image.new(mode, size, "red" if mode != "RGBA" else (255, 0, 0, 0))
    exif = Image.Exif()
    if orientation:
        exif[ExifTags.Base.Orientation] = orientation
    if taken:
        exif[ExifTags.IFD.Exif] = {ExifTags.Base.DateTimeOriginal: taken}
    exif[ExifTags.IFD.GPSInfo] = {
        ExifTags.GPS.GPSLatitudeRef: "N",
        ExifTags.GPS.GPSLatitude: (47.0, 22.0, 0.0),
        ExifTags.GPS.GPSLongitudeRef: "E",
        ExifTags.GPS.GPSLongitude: (8.0, 32.0, 0.0),
    }
    buffer = BytesIO()
    image.save(buffer, fmt, exif=exif)
    buffer.seek(0)
    return buffer


@pytest.fixture(autouse=True)
def gallery_dir(settings, tmp_path):
    settings.SNAPCOOK_GALLERY_DIR = tmp_path / "gallery"
    return settings.SNAPCOOK_GALLERY_DIR


def test_a_phone_photo_is_kept_smaller_and_without_its_place(gallery_dir) -> None:
    prepared = gallery.prepare(phone_photo(), today=TODAY)
    assert prepared.taken_on == date(2026, 11, 28)

    relative = gallery.keep(
        prepared, cooked_on=date(2026, 11, 28), slug="lasagne", token="3f9a1c0b"
    )
    assert relative == "2026/11/2026-11-28-lasagne-3f9a1c0b.jpg"
    with Image.open(gallery_dir / relative) as kept:
        assert kept.size == (2048, 1536)
        assert kept.format == "JPEG"
        assert len(kept.getexif()) == 0, "no metadata at all: no place, no camera"
        assert "exif" not in kept.info
    with Image.open(gallery_dir / ".small" / relative) as tile:
        assert min(tile.size) == gallery.SMALL


def test_a_photo_taken_sideways_is_kept_upright() -> None:
    # Orientation 6: the camera was held upright, the sensor wrote it sideways.
    prepared = gallery.prepare(phone_photo((400, 300), orientation=6), today=TODAY)
    assert prepared.image.size == (300, 400)


def test_a_small_photo_is_not_made_larger() -> None:
    assert gallery.prepare(phone_photo((800, 600)), today=TODAY).image.size == (800, 600)


@pytest.mark.parametrize(
    "taken",
    ["2038:01:19 03:14:07", "1980:01:01 00:00:00", "0000:00:00 00:00:00", "not a date"],
)
def test_a_camera_clock_set_wrong_is_not_believed(taken: str) -> None:
    assert gallery.prepare(phone_photo(taken=taken), today=TODAY).taken_on is None


def test_a_camera_a_day_ahead_of_the_server_is_believed() -> None:
    # Just after midnight in Zurich, it is still yesterday in UTC.
    prepared = gallery.prepare(phone_photo(taken="2026:12:05 00:20:00"), today=TODAY)
    assert prepared.taken_on == date(2026, 12, 5)


def test_a_screenshot_has_no_date_and_a_see_through_one_lies_on_white() -> None:
    prepared = gallery.prepare(
        phone_photo((300, 200), taken=None, fmt="PNG", mode="RGBA"), today=TODAY
    )
    assert prepared.taken_on is None
    assert prepared.image.mode == "RGB"
    assert prepared.image.getpixel((0, 0)) == (255, 255, 255)


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"just some text, not a photo at all", "not_a_photo"),
        (b"%PDF-1.7\n" + b"0" * 64, "not_a_photo"),
        (b"\x00\x00\x00\x18ftypheic" + b"\x00" * 64, "heic"),
        (phone_photo().getvalue()[:400], "not_a_photo"),  # cut off
    ],
)
def test_what_is_not_a_photo_is_refused(data: bytes, code: str) -> None:
    with pytest.raises(gallery.Unreadable) as refused:
        gallery.prepare(BytesIO(data), today=TODAY)
    assert refused.value.code == code


def test_a_missing_tile_is_made_again_and_trash_keeps_the_photo(gallery_dir) -> None:
    prepared = gallery.prepare(phone_photo(), today=TODAY)
    relative = gallery.keep(prepared, cooked_on=TODAY, slug="risotto", token="aa")
    tile = gallery_dir / ".small" / relative
    tile.unlink()
    assert gallery.small(relative) == tile and tile.is_file()

    gallery.trash(relative)
    assert not (gallery_dir / relative).exists() and not tile.exists()
    assert (gallery_dir / ".trash" / relative).is_file()


def test_a_path_never_leads_out_of_the_gallery() -> None:
    with pytest.raises(FileNotFoundError):
        gallery.path_of("../store/secret.json")
