# SPDX-License-Identifier: AGPL-3.0-or-later
"""The footer says which release is on, and which commit it was built from."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from django.conf import settings

pytestmark = pytest.mark.django_db


def test_the_version_is_the_one_ci_releases() -> None:
    pyproject = Path(settings.BASE_DIR) / "pyproject.toml"
    released = tomllib.loads(pyproject.read_text())["project"]["version"]
    assert settings.SNAPCOOK_VERSION == released


def test_the_footer_names_the_release_and_the_commit(client, settings) -> None:
    settings.SNAPCOOK_VERSION = "4.5.6"
    settings.GIT_COMMIT = "abc1234def5678"
    page = client.get("/").content.decode()
    assert "snap-cook v4.5.6 ·" in page
    assert ">abc1234</a>" in page
