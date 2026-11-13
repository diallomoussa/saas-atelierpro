"""Modèle AuditLog — journal des actions de l'éditeur."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.tenants.models import Tenant


class AuditLog(models.Model):
    """Journal immuable des actions effectuées depuis le back-office SaaS.

    Le tenant est nullable : certaines actions sont globales (création
    d'un plan tarifaire). L'acteur est nullable pour préserver la trace
    si le compte est supprimé plus tard.
    """

    class Action(models.TextChoices):
        TENANT_SUSPENDED = "tenant_suspended", "Atelier suspendu"
        TENANT_REACTIVATED = "tenant_reactivated", "Atelier réactivé"
        PLAN_CREATED = "plan_created", "Formule créée"
        PLAN_UPDATED = "plan_updated", "Formule mise à jour"
        SUBSCRIPTION_ACTIVATED = "subscription_activated", "Abonnement activé"
        SUBSCRIPTION_CANCELLED = "subscription_cancelled", "Abonnement annulé"
        LOGIN_AS_SAAS_ADMIN = "login_as_saas_admin", "Connexion éditeur"

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        verbose_name="atelier concerné",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="saas_audit_logs",
        verbose_name="acteur",
    )
    action = models.CharField("action", max_length=40, choices=Action.choices, db_index=True)
    description = models.TextField("description", blank=True)
    metadata = models.JSONField("métadonnées", default=dict, blank=True)
    ip = models.GenericIPAddressField("adresse IP", null=True, blank=True)
    created_at = models.DateTimeField("créé le", default=timezone.now, db_index=True)

    class Meta:
        verbose_name = "entrée d'audit SaaS"
        verbose_name_plural = "journal d'audit SaaS"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["-created_at"]),
            models.Index(fields=["tenant", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"[{self.created_at:%Y-%m-%d %H:%M}] {self.get_action_display()}"