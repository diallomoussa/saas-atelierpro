"""URLs de l'app employees."""

from __future__ import annotations

from django.urls import path

from apps.employees import views

app_name = "employees"

urlpatterns = [
    path("", views.EmployeeListView.as_view(), name="list"),
    path("nouveau/", views.EmployeeCreateView.as_view(), name="create"),
    path("<int:pk>/", views.EmployeeDetailView.as_view(), name="detail"),
    path("<int:pk>/modifier/", views.EmployeeUpdateView.as_view(), name="update"),
    path("<int:pk>/supprimer/", views.EmployeeDeleteView.as_view(), name="delete"),
    path("<int:pk>/paiement/", views.EmployeePaymentCreateView.as_view(), name="payment_create"),

    # Paie
    path("<int:pk>/tarifs/", views.EmployeeRatesView.as_view(), name="rates"),
    path("<int:pk>/payroll/", views.EmployeePayrollHistoryView.as_view(), name="payroll_history"),
    path("payroll/", views.PayrollPeriodListView.as_view(), name="payroll_list"),
    path("payroll/nouveau/", views.PayrollPeriodCreateView.as_view(), name="payroll_create"),
    path("payroll/<int:pk>/", views.PayrollPeriodDetailView.as_view(), name="payroll_detail"),
    path("payroll/<int:pk>/cloturer/", views.PayrollCloseView.as_view(), name="payroll_close"),
    path("payroll/<int:pk>/supprimer/", views.PayrollPeriodDeleteView.as_view(), name="payroll_delete"),
    path("payroll/<int:pk>/pdf/", views.PayrollPeriodPDFView.as_view(), name="payroll_pdf"),
    
]