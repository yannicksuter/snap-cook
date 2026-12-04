# SPDX-License-Identifier: AGPL-3.0-or-later
"""The day under a photo, in the reader's language."""

from __future__ import annotations

from datetime import date

from django import template
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _

register = template.Library()


@register.filter
def cooked_date(day: date) -> str:
    """'4 Dec' this year, '4 Dec 2025' before: the year only where it tells something."""
    if day.year == timezone.now().year:
        # Translators: a short date as Django date-format letters: j is the day,
        # M the month's short name. German: "j. M" (4. Dez).
        return date_format(day, _("j M"))
    # Translators: a short date with its year, as Django date-format letters.
    # German: "j. M Y" (4. Dez 2025).
    return date_format(day, _("j M Y"))
