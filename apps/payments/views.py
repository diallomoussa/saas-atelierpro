"""Vues de l'app payments."""

from __future__ import annotations

from datetime import date, timedelta

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, TemplateView, View

from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView
from apps.orders.models import Order
from apps.payments.forms import ExpenseForm, PaymentForm
from apps.payments.models import Expense, Payment
from apps.payments.services import get_cash_journal, total_expenses, total_income


# =====================================================================
# Paiements
# =====================================================================
class PaymentListView(TenantRequiredMixin, ListView):
    model = Payment
    template_name = "payments/payment_list.html"
    context_object_name = "payments"
    paginate_by = 20

    def get_queryset(self):
        return Payment.objects.select_related("order__client").all()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Paiements"
        return ctx


class PaymentCreateView(TenantFormMixin, CreateView):
    model = Payment
    form_class = PaymentForm
    template_name = "payments/payment_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.order = get_object_or_404(Order.objects.all(), pk=kwargs["order_pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["order"] = self.order
        return kwargs

    def form_valid(self, form):
        form.instance.order = self.order
        form.instance.tenant = self.request.tenant
        form.instance.received_by = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, f"Paiement de {form.instance.amount} FCFA enregistré.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["order"] = self.order
        ctx["page_title"] = f"Paiement — {self.order.reference}"
        return ctx

    def get_success_url(self):
        return reverse("orders:detail", kwargs={"pk": self.order.pk})


class PaymentReceiptPDFView(TenantRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        payment = get_object_or_404(
            Payment.objects.select_related("order__client"), pk=kwargs["pk"]
        )
        html = render_to_string(
            "payments/receipt_pdf.html",
            {"payment": payment, "order": payment.order, "tenant": request.tenant},
            request=request,
        )
        from weasyprint import HTML
        pdf_bytes = HTML(string=html, base_url=request.build_absolute_uri("/")).write_pdf()
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        filename = f"recu-{payment.pk}.pdf"
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        return response


# =====================================================================
# Dépenses
# =====================================================================
class ExpenseListView(TenantRequiredMixin, ListView):
    model = Expense
    template_name = "payments/expense_list.html"
    context_object_name = "expenses"
    paginate_by = 20

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Dépenses"
        return ctx


class ExpenseCreateView(TenantFormMixin, CreateView):
    model = Expense
    form_class = ExpenseForm
    template_name = "payments/expense_form.html"
    success_url = reverse_lazy("payments:expense_list")

    def form_valid(self, form):
        messages.success(self.request, "Dépense enregistrée.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouvelle dépense"
        return ctx


class ExpenseDeleteView(TenantSoftDeleteView):
    model = Expense
    template_name = "payments/expense_confirm_delete.html"

    def get_success_url(self):
        messages.success(self.request, "Dépense archivée.")
        return reverse_lazy("payments:expense_list")


# =====================================================================
# Journal de caisse
# =====================================================================
class CashJournalView(TenantRequiredMixin, TemplateView):
    template_name = "payments/cash_journal.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        today = date.today()
        start = self.request.GET.get("start") or (today - timedelta(days=30)).isoformat()
        end = self.request.GET.get("end") or today.isoformat()

        try:
            start_date = date.fromisoformat(start)
            end_date = date.fromisoformat(end)
        except ValueError:
            start_date, end_date = today - timedelta(days=30), today

        ctx["start"] = start_date
        ctx["end"] = end_date
        ctx["entries"] = get_cash_journal(self.request.tenant, start_date, end_date)
        ctx["total_income"] = total_income(self.request.tenant, start_date, end_date)
        ctx["total_expenses"] = total_expenses(self.request.tenant, start_date, end_date)
        ctx["balance"] = ctx["total_income"] - ctx["total_expenses"]
        ctx["page_title"] = "Journal de caisse"
        return ctx