"""URLs de l'app payments."""

from __future__ import annotations

from django.urls import path

from apps.payments import views

app_name = "payments"

urlpatterns = [
    # Paiements
    path("", views.PaymentListView.as_view(), name="payment_list"),
    path("commande/<int:order_pk>/nouveau/", views.PaymentCreateView.as_view(), name="payment_create"),
    path("<int:pk>/recu/", views.PaymentReceiptPDFView.as_view(), name="receipt"),

    # Dépenses
    path("depenses/", views.ExpenseListView.as_view(), name="expense_list"),
    path("depenses/nouvelle/", views.ExpenseCreateView.as_view(), name="expense_create"),
    path("depenses/<int:pk>/supprimer/", views.ExpenseDeleteView.as_view(), name="expense_delete"),

    # Journal
    path("journal/", views.CashJournalView.as_view(), name="cash_journal"),
]