"""URLs de l'app notifications."""

from __future__ import annotations

from django.urls import path

from apps.notifications import views

app_name = "notifications"

urlpatterns = [
    path("", views.NotificationListView.as_view(), name="list"),
    path("<int:pk>/lire/", views.MarkReadView.as_view(), name="mark_read"),
    path("tout-lire/", views.MarkAllReadView.as_view(), name="mark_all_read"),
]