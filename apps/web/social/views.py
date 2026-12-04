# SPDX-License-Identifier: AGPL-3.0-or-later
"""Photos of cooked dishes: added from a recipe, seen there, on Home and in the gallery.

Every view here is for anyone signed in (``social.photos``): each is a member
view in ``accounts.middleware``. A photo is found only through ``visible_photos``.

Adding is quick enough for the request: a photo is made smaller and stored, no
model reads it. Each is served by Django rather than as a static file, because
each request must be checked; an address never shows another photo, so the
browser may keep it for good.
"""

from __future__ import annotations

import uuid
from datetime import date

from django.contrib import messages
from django.db import transaction
from django.http import FileResponse, Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext
from django.views.decorators.http import require_GET, require_POST

from catalog.access import get_recipe_or_404
from social import gallery
from social.models import Photo
from social.photos import visible_photos, with_recipes

MB = 1024 * 1024
MAX_FILES = 6
# A phone's photo is 2-8 MB, a 50-megapixel one up to ~20 MB. Whatever comes in,
# what is kept is about half a megabyte (social.gallery).
MAX_PHOTO_BYTES = 25 * MB
MAX_TOTAL_BYTES = 60 * MB

PROBLEMS = {
    "none": gettext_lazy("Choose a photo to add."),
    "not_a_photo": gettext_lazy("That is not a photo snap-cook can read. Use a JPEG, PNG or WebP."),
    "heic": gettext_lazy(
        "This is an iPhone HEIC photo. Choose it from the photo picker, "
        "which sends a JPEG, or set the camera to “Most Compatible”."
    ),
    "too_large": gettext_lazy("That photo is too large."),
}


@require_POST
def add(request: HttpRequest, slug: str) -> HttpResponse:
    """Add photos of a dish to its recipe's log, dated the day each was taken."""
    row = get_recipe_or_404(request.user, slug)
    back = redirect("recipes:detail", row.slug)
    uploads = [upload for upload in request.FILES.getlist("photos") if upload]
    problem = _too_much(uploads)
    if problem:
        messages.error(request, problem)
        return back

    today = _their_today(request.POST.get("today", ""))
    prepared = []
    for upload in uploads:
        try:
            prepared.append(gallery.prepare(upload, today=today))
        except gallery.Unreadable as exc:
            messages.error(request, PROBLEMS[exc.code])
            return back

    for photo in prepared:
        token = uuid.uuid4()
        cooked_on = photo.taken_on or today
        path = gallery.keep(photo, cooked_on=cooked_on, slug=row.slug, token=token.hex[:8])
        Photo.objects.create(
            id=token,
            recipe_id=row.recipe_id,
            author=request.user,
            cooked_on=cooked_on,
            path=path,
            width=photo.image.width,
            height=photo.image.height,
        )
    count = len(prepared)
    messages.success(
        request,
        ngettext("Photo added.", "%(count)s photos added.", count) % {"count": count},
    )
    return back


@require_GET
def photo(request: HttpRequest, pk: uuid.UUID) -> FileResponse:
    """The photo itself, as large as it is kept."""
    return _image(gallery.path_of, _visible(request, pk).path)


@require_GET
def small(request: HttpRequest, pk: uuid.UUID) -> FileResponse:
    """The photo for a tile; made again if it went missing."""
    return _image(gallery.small, _visible(request, pk).path)


@require_POST
def delete(request: HttpRequest, pk: uuid.UUID) -> HttpResponse:
    """Whoever added a photo may take it out again, and so may an admin.

    The file goes aside, never away (``gallery.trash``), like a deleted recipe's.
    """
    photo = _visible(request, pk)
    if photo.author_id != request.user.pk and not request.access.admin:
        raise Http404  # someone else's photo: not theirs to delete
    with transaction.atomic():
        photo.delete()
        gallery.trash(photo.path)
    messages.success(request, _("The photo was deleted."))
    target = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        target = reverse("social:gallery")
    return redirect(target)


@require_GET
def index(request: HttpRequest) -> HttpResponse:
    """Every photo, newest first, a block for each month."""
    photos = with_recipes(
        visible_photos(request.user).select_related("author__profile"), request.user
    )
    for number, photo in enumerate(photos):
        photo.index = number
        photo.month = photo.cooked_on.replace(day=1)
    return render(request, "social/gallery.html", {"photos": photos})


def _visible(request: HttpRequest, pk: uuid.UUID) -> Photo:
    photo = visible_photos(request.user).filter(pk=pk).first()
    if photo is None:
        raise Http404
    return photo


def _image(locate, relative: str) -> FileResponse:
    try:
        handle = locate(relative).open("rb")
    except FileNotFoundError as exc:
        raise Http404 from exc
    response = FileResponse(handle, content_type="image/jpeg")
    # A photo's address never shows anything else: kept for good, by this browser only.
    response["Cache-Control"] = "private, max-age=31536000, immutable"
    return response


def _too_much(uploads: list) -> str:
    """Why these uploads are refused before they are read, or nothing."""
    if not uploads:
        return str(PROBLEMS["none"])
    if len(uploads) > MAX_FILES:
        return _("At most %(count)s photos at once.") % {"count": MAX_FILES}
    if any(upload.size > MAX_PHOTO_BYTES for upload in uploads):
        return _("Each photo can be at most %(size)s MB.") % {"size": MAX_PHOTO_BYTES // MB}
    if sum(upload.size for upload in uploads) > MAX_TOTAL_BYTES:
        return _("Together the photos can be at most %(size)s MB.") % {
            "size": MAX_TOTAL_BYTES // MB
        }
    return ""


def _their_today(hint: str) -> date:
    """Today where the photo was added: the page sends its own date.

    The server's day is UTC's, which in a European kitchen ends an hour or two
    early. The page's date is believed within a day of it, never further.
    """
    server = timezone.now().date()
    try:
        theirs = date.fromisoformat(hint)
    except ValueError:
        return server
    return theirs if abs((theirs - server).days) <= 1 else server
