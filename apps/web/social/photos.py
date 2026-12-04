# SPDX-License-Identifier: AGPL-3.0-or-later
"""Who sees the photos, and the queries every page asks of them.

A recipe's log is who cooked it, when, and how it came out: the person, the
day and the picture. Everyone **signed in** adds to it and sees it, cook or
not (decided 2026-12-04), while the recipes themselves are open to everyone.
The photos show a family's kitchen and table, so nobody signed out sees them:
the views that serve them are member views in ``accounts.middleware``, and the
pages that show photos among other things (a recipe, Home) ask ``shown_to``.

Every photo query starts from ``visible_photos``, which starts from
``catalog.access.visible_recipes``: a photo is seen only with its recipe, so a
deleted recipe's photos are out of sight with it.
"""

from __future__ import annotations

from collections.abc import Iterable

from django.db.models import OuterRef, QuerySet, Subquery

from accounts.identity import Access
from catalog.access import visible_recipes
from social.models import Photo


def shown_to(access: Access) -> bool:
    """Whether this person sees the photos, and may add some: anyone signed in."""
    return access.member


def visible_photos(user: object) -> QuerySet[Photo]:
    """The photos of the recipes ``user`` may see, newest first."""
    return Photo.objects.filter(recipe_id__in=visible_recipes(user).values("recipe_id"))


def with_recipes(photos: Iterable[Photo], user: object) -> list[Photo]:
    """The photos, each with ``.recipe`` (its catalog row), for captions and links."""
    photos = list(photos)
    rows = visible_recipes(user).filter(recipe_id__in={photo.recipe_id for photo in photos})
    by_id = {row.recipe_id: row for row in rows.only("recipe_id", "slug", "title")}
    for photo in photos:
        photo.recipe = by_id.get(photo.recipe_id)
    return [photo for photo in photos if photo.recipe is not None]


def with_cover(recipes: QuerySet) -> QuerySet:
    """Recipes, each with ``cover``: the id of its newest photo, or None."""
    newest = (
        Photo.objects.filter(recipe_id=OuterRef("recipe_id"))
        .order_by("-cooked_on", "-created_at")
        .values("pk")[:1]
    )
    return recipes.annotate(cover=Subquery(newest))
