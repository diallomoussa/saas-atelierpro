"""Vues de l'app payments."""

from __future__ import annotations

from datetime import date, timedelta

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView, View

from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView
from apps.orders.models import Order
from apps.payments.forms import ExpenseForm, PaymentForm
from apps.payments.models import Expense, Payment
from apps.payments.services import get_cash_journal, total_expenses, total_income
from apps.payments.forms import TreasuryAccountForm, TreasuryTransferForm
from apps.payments.models import Expense, Payment, TreasuryAccount, TreasuryTransfer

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
        form.instance.tenant = self.request.tenant
        messages.success(self.request, "Dépense enregistrée.")
        return super().form_valid(form)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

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

# =====================================================================
# Trésorerie
# =====================================================================
class TreasuryAccountListView(TenantRequiredMixin, ListView):
    model = TreasuryAccount
    template_name = "payments/treasury_list.html"
    context_object_name = "accounts"

    def get_queryset(self):
        return TreasuryAccount.objects.all().order_by("name")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Trésorerie"
        # Solde total
        total = sum((a.balance for a in ctx["accounts"]), 0)
        ctx["total_balance"] = total
        return ctx


class TreasuryAccountCreateView(TenantFormMixin, CreateView):
    model = TreasuryAccount
    form_class = TreasuryAccountForm
    template_name = "payments/treasury_form.html"
    success_url = reverse_lazy("payments:treasury_list")

    def form_valid(self, form):
        messages.success(self.request, "Compte créé.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouveau compte"
        ctx["submit_label"] = "Créer"
        return ctx


class TreasuryAccountUpdateView(TenantFormMixin, UpdateView):
    model = TreasuryAccount
    form_class = TreasuryAccountForm
    template_name = "payments/treasury_form.html"
    success_url = reverse_lazy("payments:treasury_list")

    def form_valid(self, form):
        messages.success(self.request, "Compte mis à jour.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier {self.object.name}"
        ctx["submit_label"] = "Enregistrer"
        return ctx


class TreasuryTransferCreateView(TenantFormMixin, CreateView):
    model = TreasuryTransfer
    form_class = TreasuryTransferForm
    template_name = "payments/treasury_transfer_form.html"
    success_url = reverse_lazy("payments:treasury_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        messages.success(
            self.request,
            f"Transfert de {form.instance.amount} FCFA enregistré.",
        )
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouveau transfert"
        ctx["submit_label"] = "Confirmer le transfert"
        return ctx


class TreasuryTransferListView(TenantRequiredMixin, ListView):
    model = TreasuryTransfer
    template_name = "payments/treasury_transfers.html"
    context_object_name = "transfers"
    paginate_by = 30

    def get_queryset(self):
        return TreasuryTransfer.objects.select_related(
            "from_account", "to_account"
        ).order_by("-transfer_date", "-id")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Transferts internes"
        return ctx