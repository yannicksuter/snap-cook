# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the family adds around a recipe: for now, photos of the dish as it came out.

DB-authoritative, like ``accounts``: nothing here can be derived from the store,
and ``reindex`` never touches it. The photo files themselves are kept under
``SNAPCOOK_GALLERY_DIR`` (``social.gallery``); a row names one.
"""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models


class Photo(models.Model):
    """A photo of a dish someone cooked: one entry in its recipe's log.

    Just the picture and the day. No caption, on purpose.

    ``recipe_id`` is the store's id, never a foreign key to ``catalog.Recipe``:
    the catalog is a cache that ``reindex --full`` empties and rebuilds, and a
    cascade from it would take every photo along. A photo whose recipe was
    deleted stays here and on disk, out of sight (``visible_photos``), and is
    back if the recipe is restored.
    """

    # A UUID, not a sequence: it is in every photo's address.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipe_id = models.CharField(max_length=40, db_index=True)
    # Kept when the person is deleted, like their recipes: the log is the family's.
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="photos"
    )
    cooked_on = models.DateField(help_text="When the photo was taken, else when it was added")
    path = models.CharField(
        max_length=200, unique=True, help_text="The file, relative to SNAPCOOK_GALLERY_DIR"
    )
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-cooked_on", "-created_at"]
        indexes = [models.Index(fields=["recipe_id", "-cooked_on", "-created_at"])]

    def __str__(self) -> str:
        return self.path
