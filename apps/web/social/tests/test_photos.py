# SPDX-License-Identifier: AGPL-3.0-or-later
"""Photos of cooked dishes, from the recipe page to Home and the gallery.

They are the family's: whoever may cook adds and sees them; anyone else sees
the recipes as before, without a trace of them. A photo lives as long as its
row and its recipe; a full reindex, which empties the catalog, keeps it.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.utils import timezone

from accounts.testing import verified
from catalog.projection import project_recipe
from snapcook_core.cooklang import parse_cook
from snapcook_core.store import FilesystemStore
from social.models import Photo
from social.tests.test_gallery import phone_photo

pytestmark = pytest.mark.django_db

_RECIPE = """---
title: Lasagne
servings: 4
lang: en
---
Layer @pasta sheets{250%g} and @ragù{600%g}, then bake.
"""


def _upload(name: str = "IMG_1234.jpg", **photo) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, phone_photo(**photo).getvalue(), content_type="image/jpeg")


@pytest.fixture
def dirs(settings, tmp_path):
    settings.SNAPCOOK_STORE_DIR = tmp_path / "store"
    settings.SNAPCOOK_SOURCES_DIR = tmp_path / "sources"
    settings.SNAPCOOK_GALLERY_DIR = tmp_path / "gallery"
    return tmp_path


@pytest.fixture
def cook(django_user_model):
    return verified(
        django_user_model.objects.create_user(username="u_nonna", email="nonna@example.com")
    )


@pytest.fixture
def lasagne(dirs, cook):
    store = FilesystemStore(dirs / "store")
    recipe = parse_cook(_RECIPE)
    store.commit(recipe, author="u_nonna", created_at="2026-11-20T20:00:00", origin="authored")
    return project_recipe(store, recipe.id, cook)


@pytest.fixture
def added(client, cook, lasagne):
    """One photo of the lasagne, added by the cook, from the recipe page."""
    client.force_login(cook)
    response = client.post(f"/r/{lasagne.slug}/photos/", {"photos": _upload()})
    assert response.status_code == 302
    return Photo.objects.get()


def test_a_cook_finds_the_photo_button_on_the_recipe(client, cook, lasagne) -> None:
    client.force_login(cook)
    page = client.get(f"/r/{lasagne.slug}/").content.decode()
    assert f'action="/r/{lasagne.slug}/photos/"' in page
    assert 'name="photos" accept="image/*" multiple' in page
    assert "From our kitchen" not in page, "no log until there is a photo"


def test_adding_a_photo_files_it_under_the_day_it_was_taken(client, added, lasagne, dirs) -> None:
    assert added.recipe_id == lasagne.recipe_id
    assert added.cooked_on == date(2026, 11, 28), "the camera's date, not today's"
    assert added.path.startswith("2026/11/2026-11-28-lasagne-")
    assert (dirs / "gallery" / added.path).is_file()
    assert (added.width, added.height) == (2048, 1536)

    page = client.get(f"/r/{lasagne.slug}/").content.decode()
    assert "Photo added." in page
    assert "From our kitchen" in page
    assert f"/photos/{added.pk}/small.jpg" in page
    assert "28 Nov" in page


def test_without_a_date_in_it_a_photo_takes_the_kitchens_today(client, cook, lasagne) -> None:
    client.force_login(cook)
    server = timezone.now().date()
    tomorrow = server + timedelta(days=1)
    client.post(
        f"/r/{lasagne.slug}/photos/",
        {"photos": _upload(taken=None), "today": tomorrow.isoformat()},
    )
    client.post(
        f"/r/{lasagne.slug}/photos/", {"photos": _upload(taken=None), "today": "1999-12-31"}
    )
    days = sorted(Photo.objects.values_list("cooked_on", flat=True))
    assert days == [server, tomorrow], "a page's date within a day is believed, no further"


def test_several_photos_at_once(client, cook, lasagne) -> None:
    client.force_login(cook)
    response = client.post(
        f"/r/{lasagne.slug}/photos/", {"photos": [_upload("a.jpg"), _upload("b.jpg")]}, follow=True
    )
    assert "2 photos added." in response.content.decode()
    assert Photo.objects.count() == 2


@pytest.mark.parametrize(
    ("upload", "message"),
    [
        (SimpleUploadedFile("notes.txt", b"not a photo"), "That is not a photo snap-cook can read"),
        (SimpleUploadedFile("IMG.HEIC", b"\x00\x00\x00\x18ftypheic" + b"\x00" * 32), "HEIC"),
    ],
)
def test_what_is_not_a_photo_is_refused_on_the_recipe(client, cook, lasagne, upload, message):
    client.force_login(cook)
    response = client.post(f"/r/{lasagne.slug}/photos/", {"photos": upload}, follow=True)
    assert message in response.content.decode()
    assert not Photo.objects.exists()


def test_no_photo_chosen_and_too_many(client, cook, lasagne) -> None:
    client.force_login(cook)
    response = client.post(f"/r/{lasagne.slug}/photos/", {}, follow=True)
    assert "Choose a photo to add." in response.content.decode()
    many = [_upload(f"{n}.jpg", size=(64, 48)) for n in range(7)]
    response = client.post(f"/r/{lasagne.slug}/photos/", {"photos": many}, follow=True)
    assert "At most 6 photos at once." in response.content.decode()
    assert not Photo.objects.exists()


def test_the_photo_and_its_tile_are_served_to_the_family(client, added) -> None:
    for url in (f"/photos/{added.pk}.jpg", f"/photos/{added.pk}/small.jpg"):
        response = client.get(url)
        assert response.status_code == 200
        assert response["Content-Type"] == "image/jpeg"
        assert "private" in response["Cache-Control"]
        assert b"".join(response.streaming_content)[:3] == b"\xff\xd8\xff"


def test_home_shows_the_newest_photos_and_the_recipe_wears_its_own(client, added, lasagne) -> None:
    page = client.get("/").content.decode()
    assert "From our kitchen" in page
    assert 'href="/photos/"' in page
    assert page.count(f"/photos/{added.pk}/small.jpg") == 2, "in the strip and on the card"
    assert "From our kitchen" not in client.get("/?q=lasagne").content.decode()


def test_the_gallery_has_every_photo_by_month(client, added, lasagne) -> None:
    page = client.get("/photos/").content.decode()
    assert "November 2026" in page
    assert f"/photos/{added.pk}/small.jpg" in page
    assert 'alt="Lasagne"' in page
    assert f'href="/r/{lasagne.slug}/"' in page, "the viewer leads to the recipe"


def test_nothing_of_the_log_shows_to_anyone_signed_out(client, added, lasagne) -> None:
    client.logout()
    page = client.get(f"/r/{lasagne.slug}/").content.decode()
    assert "From our kitchen" not in page and "/photos/" not in page
    assert "From our kitchen" not in client.get("/").content.decode()
    for url in (f"/photos/{added.pk}.jpg", f"/photos/{added.pk}/small.jpg", "/photos/"):
        assert client.get(url)["Location"].startswith("/accounts/login/")
    response = client.post(f"/r/{lasagne.slug}/photos/", {"photos": _upload()})
    assert response["Location"].startswith("/accounts/login/")
    assert Photo.objects.count() == 1


def test_anyone_signed_in_keeps_the_log(client, added, lasagne, django_user_model) -> None:
    """Not only the owner, not only cooks: who cooked it, when, and the picture."""
    guest = verified(
        django_user_model.objects.create_user(username="u_guest", email="anna.gast@example.com"),
        cook=False,
    )
    client.force_login(guest)
    page = client.get(f"/r/{lasagne.slug}/").content.decode()
    assert f'action="/r/{lasagne.slug}/photos/"' in page
    assert "/edit/" not in page, "adding a photo is not changing the recipe"
    assert client.get(f"/photos/{added.pk}.jpg").status_code == 200

    client.post(f"/r/{lasagne.slug}/photos/", {"photos": _upload(taken="2026:12:01 19:00:00")})
    newest = Photo.objects.first()
    assert (newest.author, newest.cooked_on) == (guest, date(2026, 12, 1))
    page = client.get(f"/r/{lasagne.slug}/").content.decode()
    assert '1 Dec · <span class="font-bold text-ink-2">AG</span>' in page
    assert '28 Nov · <span class="font-bold text-ink-2">NO</span>' in page


def test_a_phone_is_offered_the_camera_first(client, cook, lasagne) -> None:
    client.force_login(cook)
    page = client.get(f"/r/{lasagne.slug}/").content.decode()
    assert 'accept="image/*" capture="environment"' in page, "the camera, in the phone's sheet"
    assert "data-photo-sheet" in page and 'id="photo-sheet"' in page
    assert page.count('name="photos"') == 3, "computer, camera, photos taken before"


def test_only_who_added_a_photo_deletes_it(client, added, lasagne, dirs, django_user_model):
    other = verified(
        django_user_model.objects.create_user(username="u_zio", email="zio@example.com")
    )
    client.force_login(other)
    page = client.get(f"/r/{lasagne.slug}/").content.decode()
    assert f"/photos/{added.pk}/delete/" not in page
    assert client.post(f"/photos/{added.pk}/delete/").status_code == 404
    assert Photo.objects.filter(pk=added.pk).exists()


def test_deleting_puts_the_photo_aside(client, added, lasagne, dirs) -> None:
    page = client.get(f"/r/{lasagne.slug}/").content.decode()
    assert f'action="/photos/{added.pk}/delete/"' in page

    response = client.post(f"/photos/{added.pk}/delete/", {"next": f"/r/{lasagne.slug}/"})
    assert response["Location"] == f"/r/{lasagne.slug}/"
    assert not Photo.objects.exists()
    assert not (dirs / "gallery" / added.path).exists()
    assert (dirs / "gallery" / ".trash" / added.path).is_file()
    assert client.get(f"/photos/{added.pk}.jpg").status_code == 404


def test_after_deleting_only_a_page_of_this_site_is_next(client, added) -> None:
    response = client.post(f"/photos/{added.pk}/delete/", {"next": "https://example.com/"})
    assert response["Location"] == "/photos/"


def test_an_admin_may_delete_anyones_photo(client, added, settings, django_user_model) -> None:
    settings.SNAPCOOK_ADMIN_EMAILS = ["boss@example.com"]
    admin = verified(
        django_user_model.objects.create_user(username="u_boss", email="boss@example.com")
    )
    client.force_login(admin)
    assert client.post(f"/photos/{added.pk}/delete/").status_code == 302
    assert not Photo.objects.exists()


def test_a_full_reindex_keeps_every_photo(client, added, lasagne) -> None:
    call_command("reindex", "--full", "--yes")
    assert Photo.objects.filter(pk=added.pk).exists()
    assert client.get(f"/photos/{added.pk}.jpg").status_code == 200


def test_a_deleted_recipes_photos_go_out_of_sight_with_it(client, added, lasagne, dirs) -> None:
    client.post(f"/r/{lasagne.slug}/delete/")
    assert client.get(f"/photos/{added.pk}.jpg").status_code == 404
    assert "From our kitchen" not in client.get("/").content.decode()
    assert f"/photos/{added.pk}" not in client.get("/photos/").content.decode()
    # Kept, to come back if the recipe is restored (docs/runbooks/restore-a-recipe.md).
    assert Photo.objects.filter(pk=added.pk).exists()
    assert (dirs / "gallery" / added.path).is_file()
