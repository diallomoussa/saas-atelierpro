"""Modèle Employee et EmployeePayment."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.core.models import TenantAwareModel
from apps.core.validators import validate_positive_amount
from decimal import Decimal

class Employee(TenantAwareModel):
    """Fiche employé d'un atelier."""

    class Function(models.TextChoices):
        COUTURIER = "couturier", "Couturier / Couturière"
        APPRENTI = "apprenti", "Apprenti(e)"
        COUPEUR = "coupeur", "Coupeur / Coupeuse"
        BRODEUR = "brodeur", "Brodeur / Brodeuse"
        MANAGER = "manager", "Manager d'atelier"
        CAISSIER = "caissier", "Caissier / Caissière"
        OTHER = "other", "Autre"

    class SalaryType(models.TextChoices):
        MONTHLY = "monthly", "Salaire mensuel"
        PER_COMPLETE = "per_complete", "Par complet (à la pièce)"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employee_profile",
        verbose_name="compte utilisateur",
        help_text="Optionnel : lier à un compte de connexion.",
    )
    first_name = models.CharField("prénom", max_length=80)
    last_name = models.CharField("nom", max_length=80)
    photo = models.ImageField(
        "photo",
        upload_to="employees/photos/",
        blank=True,
        null=True,
        help_text="Optionnel : photo de l'employé.",
    )
    function = models.CharField(
        "fonction", max_length=20, choices=Function.choices, default=Function.COUTURIER
    )
    phone = models.CharField("téléphone", max_length=30, blank=True)
    address = models.TextField("adresse", blank=True)
    hire_date = models.DateField("date d'embauche", null=True, blank=True)

    salary_type = models.CharField(
        "mode de rémunération",
        max_length=20,
        choices=SalaryType.choices,
        default=SalaryType.MONTHLY,
    )
    monthly_salary = models.DecimalField(
        "salaire mensuel (FCFA)",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    price_per_complet = models.DecimalField(
        "prix par complet (FCFA)",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Montant payé pour un vêtement / complet cousu.",
    )

    is_active = models.BooleanField("actif", default=True, db_index=True)
    notes = models.TextField("notes", blank=True)

    class Meta:
        verbose_name = "employé"
        verbose_name_plural = "employés"
        ordering = ["last_name", "first_name"]
        indexes = [
            models.Index(fields=["tenant", "is_active"]),
            models.Index(fields=["tenant", "last_name"]),
        ]

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}".strip() or f"Employé #{self.pk}"

    def get_full_name(self) -> str:
        return str(self)

    def get_absolute_url(self) -> str:
        return reverse("employees:detail", kwargs={"pk": self.pk})

class PayrollPeriod(TenantAwareModel):
    """Période de paie (mois, quinzaine, semaine, etc.).

    Une fois clôturée, les lignes de paie sont figées en base et
    ne peuvent plus être recalculées (sauf action manuelle en V1.x).
    """

    label = models.CharField(
        "libellé", max_length=80,
        help_text="Ex. « Novembre 2026 », « Semaine 48 »",
    )
    start_date = models.DateField("début")
    end_date = models.DateField("fin")
    is_closed = models.BooleanField("clôturée", default=False, db_index=True)
    closed_at = models.DateTimeField("clôturée le", null=True, blank=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="closed_payroll_periods",
        verbose_name="clôturée par",
    )

    class Meta:
        verbose_name = "période de paie"
        verbose_name_plural = "périodes de paie"
        ordering = ["-start_date"]
        unique_together = [("tenant", "label")]

    def __str__(self) -> str:
        return self.label


class PayrollLine(TenantAwareModel):
    """Ligne de paie figée pour un employé sur une période clôturée."""

    period = models.ForeignKey(
        PayrollPeriod, on_delete=models.CASCADE,
        related_name="lines", verbose_name="période",
    )
    employee = models.ForeignKey(
        Employee, on_delete=models.PROTECT,
        related_name="payroll_lines", verbose_name="employé",
    )
    base_amount = models.DecimalField(
        "montant de base", max_digits=12, decimal_places=2, default=0,
    )
    advances = models.DecimalField(
        "avances", max_digits=12, decimal_places=2, default=0,
    )
    deductions = models.DecimalField(
        "retenues", max_digits=12, decimal_places=2, default=0,
    )
    net_due = models.DecimalField(
        "net à payer", max_digits=12, decimal_places=2, default=0,
    )
    paid = models.DecimalField(
        "déjà payé", max_digits=12, decimal_places=2, default=0,
    )
    balance = models.DecimalField(
        "solde", max_digits=12, decimal_places=2, default=0,
    )
    details = models.JSONField(
        "détails", default=dict, blank=True,
        help_text="Détail des calculs pour traçabilité.",
    )
    computed_at = models.DateTimeField("calculée le", auto_now_add=True)

    class Meta:
        verbose_name = "ligne de paie"
        verbose_name_plural = "lignes de paie"
        ordering = ["employee__last_name", "employee__first_name"]
        unique_together = [("tenant", "period", "employee")]

    def __str__(self) -> str:
        return f"{self.employee.get_full_name()} — {self.period.label} : {self.net_due} F"

    def save(self, *args, **kwargs):
        if self.period_id and not self.tenant_id:
            self.tenant_id = self.period.tenant_id
        super().save(*args, **kwargs)

class EmployeePayment(TenantAwareModel):
    """Paiement de salaire ou rémunération à un employé."""

    class PaymentType(models.TextChoices):
        SALARY = "salary", "Salaire mensuel"
        COMPLET = "complet", "Complet (à la pièce)"
        BONUS = "bonus", "Prime / Bonus"
        ADVANCE = "advance", "Avance"
        DEDUCTION = "deduction", "Retenue"
        OTHER = "other", "Autre"

    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="payments",
        verbose_name="employé",
    )
    amount = models.DecimalField(
        "montant",
        max_digits=12,
        decimal_places=2,
        validators=[validate_positive_amount],
    )
    payment_type = models.CharField(
        "type",
        max_length=20,
        choices=PaymentType.choices,
        default=PaymentType.SALARY,
    )
    payment_date = models.DateField("date", default=timezone.localdate)
    reference_period = models.CharField(
        "période couverte",
        max_length=50,
        blank=True,
        help_text="Ex. Novembre 2026",
    )
    notes = models.TextField("notes", blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employee_payments",
    )

    # ✅ AJOUT : rattachement optionnel à une période de paie clôturée
    payroll_period = models.ForeignKey(
        PayrollPeriod,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments",
        verbose_name="période de paie",
        help_text="Optionnel : rattacher ce paiement à une période clôturée.",
    )

    class Meta:
        verbose_name = "paiement employé"
        verbose_name_plural = "paiements employés"
        ordering = ["-payment_date", "-id"]

    def __str__(self):
        return f"{self.employee.get_full_name()} - {self.amount} FCFA"

    def save(self, *args, **kwargs):
        if self.employee_id and not self.tenant_id:
            self.tenant_id = self.employee.tenant_id
        super().save(*args, **kwargs)

class EmployeeGarmentRate(TenantAwareModel):
    """Tarif à la pièce d'un employé pour un type de vêtement donné.

    Si une ligne existe pour un couple (employé, type de vêtement),
    c'est ce tarif qui prévaut sur le `price_per_complet` de l'employé.
    Sinon, on retombe sur le prix par défaut.
    """

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="garment_rates",
        verbose_name="employé",
    )
    garment_type = models.ForeignKey(
        "measurements.GarmentType",
        on_delete=models.PROTECT,
        related_name="employee_rates",
        verbose_name="type de vêtement",
    )
    rate = models.DecimalField(
        "tarif (FCFA)",
        max_digits=12,
        decimal_places=2,
        validators=[validate_positive_amount],
    )

    class Meta:
        verbose_name = "tarif par type de vêtement"
        verbose_name_plural = "tarifs par type de vêtement"
        ordering = ["garment_type__order", "garment_type__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "employee", "garment_type"],
                condition=models.Q(is_deleted=False),
                name="unique_active_rate_per_employee_garment_type",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.employee.get_full_name()} — {self.garment_type.name} : {self.rate} F"

    def save(self, *args, **kwargs):
        if self.employee_id and not self.tenant_id:
            self.tenant_id = self.employee.tenant_id
        super().save(*args, **kwargs)


def get_effective_rate(employee: Employee, garment_type) -> "Decimal | None":
    """Tarif effectif pour un employé sur un type de vêtement donné.

    Priorité :
      1. Tarif spécifique `EmployeeGarmentRate` (s'il existe et est actif).
      2. `employee.price_per_complet` (fallback).
      3. None si l'employé n'a pas de `price_per_complet`.
    """
    from decimal import Decimal

    specific = EmployeeGarmentRate.all_objects.filter(
        employee=employee,
        garment_type=garment_type,
        is_deleted=False,
    ).first()
    if specific is not None:
        return specific.rate
    return employee.price_per_complet