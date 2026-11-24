"""Vues du tableau de bord et des rapports."""

from __future__ import annotations

from datetime import date, timedelta
from apps.dashboard.services import get_accounting_report
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.views.generic import TemplateView

from apps.core.mixins import TenantRequiredMixin
from apps.dashboard.services import (
    get_dashboard_kpis,
    get_low_stock_items,
    get_orders_by_status,
    get_recent_activity,
    get_report_data,
    get_sales_chart,
    get_upcoming_deliveries,
)


def root_view(request):
    """Dispatch racine `/` selon le rôle."""
    if request.user.is_authenticated:
        if getattr(request.user, "is_saas_admin", False):
            return redirect("saas_admin:dashboard")
        return redirect("dashboard:home")
    return render(request, "home.html")


class HomeView(TenantRequiredMixin, TemplateView):
    template_name = "dashboard/home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.request.tenant
        ctx["page_title"] = "Tableau de bord"
        ctx["kpis"] = get_dashboard_kpis(tenant)
        ctx["sales_chart"] = get_sales_chart(tenant, months=6)
        ctx["status_chart"] = get_orders_by_status(tenant)
        ctx["activity"] = get_recent_activity(tenant, limit=5)
        ctx["upcoming"] = get_upcoming_deliveries(tenant, limit=5)
        ctx["low_stock"] = get_low_stock_items(tenant, limit=5)
        return ctx


class ReportsView(TenantRequiredMixin, TemplateView):
    template_name = "dashboard/reports.html"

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
        ctx["page_title"] = "Rapports"
        ctx["data"] = get_report_data(self.request.tenant, start_date, end_date)
        return ctx


class ReportPDFView(TenantRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        today = date.today()
        start = request.GET.get("start") or (today - timedelta(days=30)).isoformat()
        end = request.GET.get("end") or today.isoformat()
        try:
            start_date = date.fromisoformat(start)
            end_date = date.fromisoformat(end)
        except ValueError:
            start_date, end_date = today - timedelta(days=30), today
        html = render_to_string(
            "dashboard/report_pdf.html",
            {"tenant": request.tenant, "data": get_report_data(request.tenant, start_date, end_date)},
            request=request,
        )
        from weasyprint import HTML
        pdf = HTML(string=html, base_url=request.build_absolute_uri("/")).write_pdf()
        response = HttpResponse(pdf, content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="rapport-{start_date.isoformat()}-{end_date.isoformat()}.pdf"'
        return response


class ReportExcelView(TenantRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        from openpyxl import Workbook
        from openpyxl.styles import Font

        today = date.today()
        start = request.GET.get("start") or (today - timedelta(days=30)).isoformat()
        end = request.GET.get("end") or today.isoformat()
        try:
            start_date = date.fromisoformat(start)
            end_date = date.fromisoformat(end)
        except ValueError:
            start_date, end_date = today - timedelta(days=30), today

        data = get_report_data(request.tenant, start_date, end_date)
        wb = Workbook()

        ws = wb.active
        ws.title = "Résumé"
        ws["A1"] = f"Rapport — {request.tenant.name}"
        ws["A1"].font = Font(bold=True, size=14)
        ws["A2"] = f"Période : {start_date.isoformat()} → {end_date.isoformat()}"
        ws.append([])
        ws.append(["Indicateur", "Valeur"])
        ws.append(["Chiffre d'affaires", float(data["revenue"])])
        ws.append(["Dépenses", float(data["expenses"])])
        ws.append(["Bénéfice", float(data["profit"])])
        ws.append(["Commandes", data["orders_count"]])
        ws.append(["Montant commandes", float(data["orders_total_amount"])])

        ws2 = wb.create_sheet("Paiements")
        ws2.append(["Date", "Commande", "Client", "Montant", "Mode"])
        for p in data["payments"]:
            ws2.append([p.payment_date.isoformat(), p.order.reference, p.order.client.get_full_name(), float(p.amount), p.get_method_display()])

        ws3 = wb.create_sheet("Dépenses")
        ws3.append(["Date", "Catégorie", "Description", "Montant"])
        for e in data["expenses_list"]:
            ws3.append([e.expense_date.isoformat(), e.get_category_display(), e.description, float(e.amount)])

        response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="rapport-{start_date.isoformat()}-{end_date.isoformat()}.xlsx"'
        wb.save(response)
        return response

class AccountingView(TenantRequiredMixin, TemplateView):
    template_name = "dashboard/accounting.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        today = date.today()
        start = self.request.GET.get("start") or (today - timedelta(days=90)).isoformat()
        end = self.request.GET.get("end") or today.isoformat()
        try:
            start_date = date.fromisoformat(start)
            end_date = date.fromisoformat(end)
        except ValueError:
            start_date, end_date = today - timedelta(days=90), today
        ctx["page_title"] = "Comptabilité"
        ctx["data"] = get_accounting_report(self.request.tenant, start_date, end_date)
        return ctx


class AccountingExcelView(TenantRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        from openpyxl import Workbook
        from openpyxl.styles import Font

        today = date.today()
        start = request.GET.get("start") or (today - timedelta(days=90)).isoformat()
        end = request.GET.get("end") or today.isoformat()
        try:
            start_date = date.fromisoformat(start)
            end_date = date.fromisoformat(end)
        except ValueError:
            start_date, end_date = today - timedelta(days=90), today

        data = get_accounting_report(request.tenant, start_date, end_date)
        wb = Workbook()

        # Onglet 1 : Synthèse
        ws = wb.active
        ws.title = "Synthèse"
        ws["A1"] = f"Rapport comptable — {request.tenant.name}"
        ws["A1"].font = Font(bold=True, size=14)
        ws["A2"] = f"Période : {start_date.isoformat()} → {end_date.isoformat()}"
        ws.append([])
        ws.append(["Indicateur", "Montant (FCFA)"])
        ws.append(["Total recettes", data["total_income"]])
        ws.append(["Total dépenses", data["total_expenses"]])
        ws.append(["Bénéfice net", data["total_profit"]])

        # Onglet 2 : Recettes par méthode
        ws2 = wb.create_sheet("Recettes")
        ws2.append(["Mode de paiement", "Montant (FCFA)"])
        for row in data["income_by_method"]:
            ws2.append([row["label"], float(row["total"])])

        # Onglet 3 : Dépenses par catégorie
        ws3 = wb.create_sheet("Dépenses")
        ws3.append(["Catégorie", "Montant (FCFA)"])
        for row in data["expenses_by_category"]:
            ws3.append([row["label"], float(row["total"])])

        # Onglet 4 : Vue mensuelle
        ws4 = wb.create_sheet("Vue mensuelle")
        ws4.append(["Mois", "Recettes", "Dépenses", "Bénéfice"])
        for row in data["monthly"]:
            ws4.append([
                row["month"].strftime("%B %Y"),
                row["income"],
                row["expenses"],
                row["profit"],
            ])

        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = (
            f'attachment; filename="comptabilite-{start_date}-{end_date}.xlsx"'
        )
        wb.save(response)
        return response


class AccountingPDFView(TenantRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        today = date.today()
        start = request.GET.get("start") or (today - timedelta(days=90)).isoformat()
        end = request.GET.get("end") or today.isoformat()
        try:
            start_date = date.fromisoformat(start)
            end_date = date.fromisoformat(end)
        except ValueError:
            start_date, end_date = today - timedelta(days=90), today

        html = render_to_string(
            "dashboard/accounting_pdf.html",
            {
                "tenant": request.tenant,
                "data": get_accounting_report(request.tenant, start_date, end_date),
            },
            request=request,
        )
        from weasyprint import HTML
        pdf = HTML(string=html, base_url=request.build_absolute_uri("/")).write_pdf()
        response = HttpResponse(pdf, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'inline; filename="comptabilite-{start_date}-{end_date}.pdf"'
        )
        return response