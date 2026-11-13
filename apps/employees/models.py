"""Modèle Employee."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.urls import reverse

from apps.core.models import TenantAwareModel


class Employee(TenantAwareModel):
    """Fiche employé d'un atelier.

    Un employé peut être lié (optionnellement) à un compte utilisateur
    (pour ceux qui se connectent) mais existe indépendamment.
    """

    class Function(models.TextChoices):
        COUTURIER = "couturier", "Couturier / Couturière"
        APPRENTI = "apprenti", "Apprenti(e)"
        COUPEUR = "coupeur", "Coupeur / Coupeuse"
        BRODEUR = "brodeur", "Brodeur / Brodeuse"
        MANAGER = "manager", "Manager d'atelier"
        CAISSIER = "caissier", "Caissier / Caissière"
        OTHER = "other", "Autre"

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
    function = models.CharField(
        "fonction", max_length=20, choices=Function.choices, default=Function.COUTURIER
    )
    phone = models.CharField("téléphone", max_length=30, blank=True)
    hire_date = models.DateField("date d'embauche", null=True, blank=True)
    monthly_salary = models.DecimalField(
        "salaire mensuel (FCFA)",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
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