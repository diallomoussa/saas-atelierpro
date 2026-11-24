"""URLs de l'app production."""

from __future__ import annotations

from django.urls import path

from apps.production import views

app_name = "production"

urlpatterns = [
    path("", views.ProductionOrdersListView.as_view(), name="list"),
    path("order/<int:pk>/", views.OrderProductionView.as_view(), name="order"),
    # ⚠️ ORDRE CRITIQUE : "assign" AVANT "<str:action>" pour éviter le conflit
    path("progress/<int:pk>/assign/", views.AssignEmployeeView.as_view(), name="progress_assign"),
    path("progress/<int:pk>/<str:action>/", views.ProgressActionView.as_view(), name="progress_action"),
    path("stages/", views.StageListView.as_view(), name="stage_list"),
    path("stages/nouveau/", views.StageCreateView.as_view(), name="stage_create"),
    path("stages/<int:pk>/modifier/", views.StageUpdateView.as_view(), name="stage_update"),
    path("stages/<int:pk>/supprimer/", views.StageDeleteView.as_view(), name="stage_delete"),
]