"""Vues de l'app employees."""

from __future__ import annotations

from django.contrib import messages
from django.db.models import Q
from django.urls import reverse, reverse_lazy
from django.views.generic import DetailView, ListView, TemplateView
from django.views.generic.edit import CreateView, UpdateView

from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView
from apps.employees.forms import EmployeeForm, EmployeeGarmentRateForm, EmployeePaymentForm
from apps.employees.models import Employee, EmployeeGarmentRate, EmployeePayment
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse

from apps.measurements.models import GarmentType

class EmployeeListView(TenantRequiredMixin, ListView):
    model = Employee
    template_name = "employees/list.html"
    context_object_name = "employees"
    paginate_by = 20

    def get_queryset(self):
        qs = Employee.objects.all()
        q = self.request.GET.get("q", "").strip()
        active = self.request.GET.get("active")
        if q:
            qs = qs.filter(
                Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(phone__icontains=q)
            )
        if active == "1":
            qs = qs.filter(is_active=True)
        elif active == "0":
            qs = qs.filter(is_active=False)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Employés"
        ctx["q"] = self.request.GET.get("q", "")
        ctx["active"] = self.request.GET.get("active", "")
        return ctx


class EmployeeDetailView(TenantRequiredMixin, DetailView):
    model = Employee
    template_name = "employees/detail.html"
    context_object_name = "employee"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = self.object.get_full_name()
        ctx["assignments"] = (
            self.object.production_tasks.select_related("order", "stage")
            .filter(is_deleted=False)
            .order_by("-created_at")[:20]
        )
        ctx["payments"] = (
            self.object.payments.select_related("created_by")
            .filter(is_deleted=False)
            .order_by("-payment_date")[:20]
        )
        return ctx


class EmployeeCreateView(TenantFormMixin, CreateView):
    model = Employee
    form_class = EmployeeForm
    template_name = "employees/form.html"
    success_url = reverse_lazy("employees:list")

    def form_valid(self, form):
        # Assigne explicitement le tenant (sécurité en plus du mixin)
        form.instance.tenant = self.request.tenant
        try:
            response = super().form_valid(form)
            messages.success(self.request, f"Employé « {form.instance.get_full_name()} » créé.")
            return response
        except Exception as exc:
            # Capture toute erreur silencieuse (ex. IntegrityError, ValidationError tardive)
            import logging
            logger = logging.getLogger(__name__)
            logger.exception("Erreur à la création d'un employé : %s", exc)
            messages.error(
                self.request,
                f"Impossible de créer l'employé : {exc}",
            )
            return self.form_invalid(form)

    def form_invalid(self, form):
        # Loggue les erreurs pour diagnostic
        import logging
        logger = logging.getLogger(__name__)
        logger.warning("Formulaire employé invalide : %s", form.errors.as_json())
        messages.error(
            self.request,
            "Le formulaire contient des erreurs. Vérifiez les champs ci-dessous.",
        )
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouvel employé"
        ctx["submit_label"] = "Créer"
        return ctx

class EmployeeUpdateView(TenantFormMixin, UpdateView):
    model = Employee
    form_class = EmployeeForm
    template_name = "employees/form.html"
    success_url = reverse_lazy("employees:list")

    def form_valid(self, form):
        messages.success(self.request, "Employé mis à jour.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier {self.object.get_full_name()}"
        ctx["submit_label"] = "Enregistrer"
        return ctx


class EmployeeDeleteView(TenantSoftDeleteView):
    model = Employee
    template_name = "employees/confirm_delete.html"

    def get_success_url(self):
        messages.success(self.request, "Employé archivé.")
        return reverse_lazy("employees:list")

class EmployeePaymentCreateView(TenantFormMixin, CreateView):
    model = EmployeePayment
    form_class = EmployeePaymentForm
    template_name = "employees/payment_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.employee = get_object_or_404(Employee.objects.all(), pk=kwargs["pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["employee"] = self.employee
        return kwargs

    def form_valid(self, form):
        form.instance.employee = self.employee
        form.instance.tenant = self.request.tenant
        form.instance.created_by = self.request.user
        messages.success(
            self.request,
            f"Paiement de {form.instance.amount} FCFA enregistré pour {self.employee.get_full_name()}.",
        )
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["employee"] = self.employee
        ctx["page_title"] = f"Paiement pour {self.employee.get_full_name()}"
        return ctx

    def get_success_url(self):
        return reverse("employees:detail", kwargs={"pk": self.employee.pk})


class EmployeeRatesView(TenantRequiredMixin, TemplateView):
    """Gestion des tarifs par type de vêtement d'un employé."""

    template_name = "employees/rates.html"

    def dispatch(self, request, *args, **kwargs):
        self.employee = get_object_or_404(Employee.objects.all(), pk=kwargs["pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["employee"] = self.employee
        ctx["page_title"] = f"Tarifs — {self.employee.get_full_name()}"

        # Construit la liste des types avec leur tarif effectif
        rows = []
        all_types = GarmentType.objects.all().order_by("order", "name")
        for gt in all_types:
            specific = EmployeeGarmentRate.all_objects.filter(
                employee=self.employee, garment_type=gt, is_deleted=False
            ).first()
            rows.append({
                "garment_type": gt,
                "specific_rate": specific,
                "rate": specific.rate if specific else None,
                "fallback": self.employee.price_per_complet,
            })
        ctx["rows"] = rows
        ctx["has_default"] = self.employee.price_per_complet is not None

        # Assure qu'un formulaire est TOUJOURS disponible dans le contexte.
        # - Sur GET : formulaire vide (pour afficher les champs).
        # - Sur POST invalide : formulaire déjà bound (passé dans ctx["form"]
        #   par la méthode post() avant l'appel).
        if "form" not in ctx:
            ctx["form"] = EmployeeGarmentRateForm(employee=self.employee)

        return ctx

    def post(self, request, *args, **kwargs):
        """Traite l'ajout/édition d'un tarif ou la suppression."""
        action = request.POST.get("action", "save")

        if action == "delete":
            rate_id = request.POST.get("rate_id")
            rate = get_object_or_404(
                EmployeeGarmentRate.objects.filter(employee=self.employee),
                pk=rate_id,
            )
            rate.soft_delete()
            messages.success(request, f"Tarif supprimé : {rate.garment_type.name}.")
            return redirect("employees:rates", pk=self.employee.pk)

        # Sinon, sauvegarde d'un nouveau tarif
        form = EmployeeGarmentRateForm(request.POST, employee=self.employee)
        if form.is_valid():
            rate = form.save(commit=False)
            rate.employee = self.employee
            rate.tenant = self.employee.tenant
            try:
                rate.save()
                messages.success(
                    request,
                    f"Tarif enregistré : {rate.garment_type.name} — {rate.rate} FCFA.",
                )
                return redirect("employees:rates", pk=self.employee.pk)
            except Exception as exc:
                messages.error(request, f"Impossible d'enregistrer : {exc}")
        else:
            messages.error(request, "Formulaire invalide.")

        # Re-render avec erreurs
        ctx = self.get_context_data()
        ctx["form"] = form
        return self.render_to_response(ctx)