# SPDX-License-Identifier: AGPL-3.0-or-later
"""Photos of cooked dishes. Every view is for those who may cook (social.photos)."""

from django.urls import path

from social import views

app_name = "social"

urlpatterns = [
    path("r/<slug:slug>/photos/", views.add, name="add"),
    path("photos/", views.index, name="gallery"),
    path("photos/<uuid:pk>.jpg", views.photo, name="photo"),
    path("photos/<uuid:pk>/small.jpg", views.small, name="small"),
    path("photos/<uuid:pk>/delete/", views.delete, name="delete"),
]
