"""URLs de l'app dashboard."""

from __future__ import annotations

from django.urls import path

from apps.dashboard import views

app_name = "dashboard"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("reports/", views.ReportsView.as_view(), name="reports"),
    path("reports/pdf/", views.ReportPDFView.as_view(), name="report_pdf"),
    path("reports/excel/", views.ReportExcelView.as_view(), name="report_excel"),
    path("comptabilite/", views.AccountingView.as_view(), name="accounting"),
    path("comptabilite/excel/", views.AccountingExcelView.as_view(), name="accounting_excel"),
    path("comptabilite/pdf/", views.AccountingPDFView.as_view(), name="accounting_pdf"),
]