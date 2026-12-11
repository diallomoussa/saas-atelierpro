"""Modèles de l'app tenants : Tenant, TenantSettings, Plan, Subscription.

Architecture :
  - Tenant : l'atelier client (multi-tenant, isolation via middleware + manager).
  - TenantSettings : paramètres propres à un atelier (1-1 avec Tenant).
  - Plan : formules tarifaires proposées par l'éditeur du SaaS.
  - Subscription : abonnement d'un atelier à une formule (avec historique).

La relation Tenant <-> Subscription est 1-N (historique des abonnements),
mais un seul abonnement est "courant" (status ∈ {trial, active}). L'unicité
applicative est gérée dans apps/tenants/services.py.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class Tenant(models.Model):
    """Un atelier de couture client du SaaS."""

    class Status(models.TextChoices):
        TRIAL = "trial", "Essai"
        ACTIVE = "active", "Actif"
        SUSPENDED = "suspended", "Suspendu"
        CANCELLED = "cancelled", "Résilié"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField("nom", max_length=150)
    slug = models.SlugField("identifiant", max_length=80, unique=True, blank=True)
    status = models.CharField(
        "statut",
        max_length=20,
        choices=Status.choices,
        default=Status.TRIAL,
        db_index=True,
    )
    created_at = models.DateTimeField("créé le", auto_now_add=True)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    class Meta:
        verbose_name = "atelier"
        verbose_name_plural = "ateliers"
        ordering = ["name"]
        indexes = [models.Index(fields=["status"])]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:80] or "atelier"
            slug = base
            counter = 1
            while Tenant.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                counter += 1
                slug = f"{base}-{counter}"
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def initials(self) -> str:
        """Retourne 2 lettres pour l'avatar (ex. 'MASS FASHION' → 'MF')."""
        words = [w for w in self.name.split() if w]
        if len(words) >= 2:
            return (words[0][:1] + words[1][:1]).upper()
        if words:
            return words[0][:2].upper()
        return "AP"

    # ------------------------------------------------------------------
    # Aides à la lecture de l'abonnement courant
    # ------------------------------------------------------------------
    @property
    def current_subscription(self) -> "Subscription | None":
        """Retourne l'abonnement actif ou en essai le plus récent, ou None."""
        return (
            self.subscriptions.filter(
                status__in=[Subscription.Status.TRIAL, Subscription.Status.ACTIVE]
            )
            .order_by("-created_at")
            .first()
        )

    @property
    def has_active_subscription(self) -> bool:
        """Vrai si l'atelier dispose d'un abonnement actif ou en essai."""
        return self.current_subscription is not None


class TenantSettings(models.Model):
    """Paramètres configurables d'un atelier (1-1 avec Tenant)."""

    class Currency(models.TextChoices):
        XOF = "XOF", "Franc CFA (XOF)"
        # Placeholder : d'autres devises seront ajoutées en V1.4.

    tenant = models.OneToOneField(
        Tenant,
        on_delete=models.CASCADE,
        related_name="tenant_settings",
        primary_key=True,
    )
    logo = models.ImageField("logo", upload_to="tenants/logos/", blank=True, null=True)
    address = models.TextField("adresse", blank=True)
    phone = models.CharField("téléphone", max_length=30, blank=True)
    email = models.EmailField("email", blank=True)
    currency = models.CharField(
        "devise",
        max_length=3,
        choices=Currency.choices,
        default=Currency.XOF,
    )
    timezone = models.CharField("fuseau horaire", max_length=64, default="Africa/Bamako")
    default_reference_prefix = models.CharField(
        "préfixe commandes",
        max_length=10,
        default="CMD",
        help_text="Préfixe utilisé pour la référence automatique des commandes.",
    )
    receipt_prefix = models.CharField(
        "préfixe reçus", max_length=10, default="REC"
    )
    payment_terms = models.TextField(
        "conditions de paiement",
        blank=True,
        help_text="Mentions imprimées sur les devis, factures et reçus.",
    )

    # Messages WhatsApp pré-remplis (Feature 2 - v1.2.0)
    # Variables disponibles : {prenom}, {ref}, {solde}, {acompte}, {boutique}, {date_livraison}
    message_order_ready = models.TextField(
        "message WhatsApp — commande prête",
        blank=True,
        help_text=(
            "Envoyé quand la commande est prête. "
            "Variables : {prenom}, {ref}, {boutique}."
        ),
    )
    message_balance_reminder = models.TextField(
        "message WhatsApp — rappel solde",
        blank=True,
        help_text=(
            "Envoyé pour rappeler le solde. "
            "Variables : {prenom}, {ref}, {solde}, {boutique}."
        ),
    )
    message_order_confirmed = models.TextField(
        "message WhatsApp — confirmation",
        blank=True,
        help_text=(
            "Envoyé à la confirmation. "
            "Variables : {prenom}, {ref}, {acompte}, {boutique}."
        ),
    )
    created_at = models.DateTimeField("créé le", auto_now_add=True)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    class Meta:
        verbose_name = "paramètres d'atelier"
        verbose_name_plural = "paramètres d'atelier"

    def __str__(self) -> str:
        return f"Paramètres de {self.tenant.name}"


class Plan(models.Model):
    """Formule tarifaire proposée par l'éditeur du SaaS."""

    name = models.CharField("nom", max_length=80, unique=True)
    slug = models.SlugField("identifiant", max_length=80, unique=True, blank=True)
    description = models.TextField("description", blank=True)
    price_monthly = models.DecimalField(
        "prix mensuel (XOF)",
        max_digits=10,
        decimal_places=2,
        default=Decimal("0"),
    )
    price_yearly = models.DecimalField(
        "prix annuel (XOF)",
        max_digits=10,
        decimal_places=2,
        default=Decimal("0"),
        help_text="Montant total facturé une fois par an (généralement avec remise).",
    )
    max_users = models.PositiveIntegerField(
        "utilisateurs max",
        null=True,
        blank=True,
        help_text="Vide = illimité.",
    )
    max_orders_per_month = models.PositiveIntegerField(
        "commandes max / mois",
        null=True,
        blank=True,
        help_text="Vide = illimité.",
    )
    max_clients = models.PositiveIntegerField(
        "clients max",
        null=True,
        blank=True,
        help_text="Vide = illimité.",
    )
    features = models.JSONField(
        "fonctionnalités",
        default=dict,
        blank=True,
        help_text="Drapeaux booléens : production, inventory, reports_pdf, etc.",
    )
    is_active = models.BooleanField("actif", default=True, db_index=True)
    sort_order = models.PositiveIntegerField("ordre d'affichage", default=0)
    created_at = models.DateTimeField("créé le", auto_now_add=True)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    class Meta:
        verbose_name = "formule tarifaire"
        verbose_name_plural = "formules tarifaires"
        ordering = ["sort_order", "price_monthly"]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:80] or "plan"
            slug = base
            counter = 1
            while Plan.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                counter += 1
                slug = f"{base}-{counter}"
            self.slug = slug
        super().save(*args, **kwargs)


class Subscription(models.Model):
    """Abonnement d'un atelier à une formule tarifaire.

    Un atelier peut avoir plusieurs enregistrements (historique). Le courant
    est celui dont le statut est `trial` ou `active` (voir services).
    """

    class Status(models.TextChoices):
        TRIAL = "trial", "Essai"
        ACTIVE = "active", "Actif"
        PAST_DUE = "past_due", "En retard de paiement"
        CANCELLED = "cancelled", "Annulé"
        EXPIRED = "expired", "Expiré"

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="subscriptions",
        verbose_name="atelier",
    )
    plan = models.ForeignKey(
        Plan,
        on_delete=models.PROTECT,
        related_name="subscriptions",
        verbose_name="formule",
    )
    status = models.CharField(
        "statut",
        max_length=20,
        choices=Status.choices,
        default=Status.TRIAL,
        db_index=True,
    )
    is_trial = models.BooleanField("période d'essai", default=False)
    trial_ends_at = models.DateTimeField("fin d'essai", null=True, blank=True)
    started_at = models.DateTimeField("début", default=timezone.now)
    current_period_start = models.DateField("début période", null=True, blank=True)
    current_period_end = models.DateField("fin période", null=True, blank=True)
    cancelled_at = models.DateTimeField("annulé le", null=True, blank=True)
    created_at = models.DateTimeField("créé le", auto_now_add=True)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    class Meta:
        verbose_name = "abonnement"
        verbose_name_plural = "abonnements"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "status"]),
            models.Index(fields=["status", "current_period_end"]),
        ]

    def __str__(self) -> str:
        return f"{self.tenant.name} — {self.plan.name} ({self.get_status_display()})"

    @property
    def is_active(self) -> bool:
        return self.status in {self.Status.TRIAL, self.Status.ACTIVE}

    @property
    def is_trial_expired(self) -> bool:
        if not self.is_trial or not self.trial_ends_at:
            return False
        return timezone.now() >= self.trial_ends_at

class SubscriptionPayment(models.Model):
    """Paiement d'abonnement enregistré par l'éditeur SaaS."""

    class Method(models.TextChoices):
        MOBILE_MONEY = "mobile_money", "Mobile Money"
        BANK = "bank", "Virement bancaire"
        CASH = "cash", "Espèces"
        OTHER = "other", "Autre"

    class Period(models.TextChoices):
        MONTHLY = "monthly", "1 mois"
        SEMESTER = "semester", "6 mois"
        YEARLY = "yearly", "1 an"

    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.PROTECT,
        related_name="payments",
        verbose_name="abonnement",
    )
    amount = models.DecimalField("montant", max_digits=12, decimal_places=2)
    method = models.CharField("mode de paiement", max_length=20, choices=Method.choices)
    period = models.CharField("période", max_length=10, choices=Period.choices)
    paid_at = models.DateTimeField("payé le", auto_now_add=True)
    reference = models.CharField("référence externe", max_length=100, blank=True)
    notes = models.TextField("notes", blank=True)

    class Meta:
        verbose_name = "paiement d'abonnement"
        verbose_name_plural = "paiements d'abonnement"
        ordering = ["-paid_at"]

    def __str__(self) -> str:
        return f"{self.subscription.tenant.name} — {self.amount} FCFA ({self.get_period_display()})"