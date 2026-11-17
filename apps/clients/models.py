"""Modèle Client."""

from __future__ import annotations

from django.db import models
from django.urls import reverse

from apps.core.models import TenantAwareModel
from apps.core.utils import normalize_phone


class Client(TenantAwareModel):
    """Client d'un atelier de couture."""

    class Gender(models.TextChoices):
        MALE = "M", "Homme"
        FEMALE = "F", "Femme"
        OTHER = "O", "Autre"
        UNSPECIFIED = "", "Non précisé"

    nom = models.CharField("nom", max_length=80)
    prenom = models.CharField("prénom", max_length=80, blank=True)
    telephone = models.CharField("téléphone", max_length=30, blank=True, db_index=True)
    whatsapp = models.CharField("WhatsApp", max_length=30, blank=True)
    email = models.EmailField("email", blank=True)
    adresse = models.TextField("adresse", blank=True)
    ville = models.CharField("ville", max_length=80, blank=True, db_index=True)
    genre = models.CharField(
        "genre",
        max_length=1,
        choices=Gender.choices,
        default=Gender.UNSPECIFIED,
        blank=True,
    )
    notes = models.TextField("notes", blank=True)
    photo = models.ImageField(
        "photo", 
        upload_to="clients/photos/", 
        blank=True, 
        null=True,
        help_text="Optionnel : photo du client."
    )
    class Meta:
        verbose_name = "client"
        verbose_name_plural = "clients"
        ordering = ["nom", "prenom"]
        indexes = [
            models.Index(fields=["tenant", "nom", "prenom"]),
            models.Index(fields=["tenant", "telephone"]),
            models.Index(fields=["tenant", "ville"]),
        ]

    def __str__(self) -> str:
        return self.get_full_name()

    def get_full_name(self) -> str:
        parts = [self.prenom.strip(), self.nom.strip()]
        return " ".join(p for p in parts if p) or f"Client #{self.pk}"

    def get_absolute_url(self) -> str:
        return reverse("clients:detail", kwargs={"pk": self.pk})

    def clean(self) -> None:
        super().clean()
        # Normalise le téléphone (chiffres uniquement)
        if self.telephone:
            self.telephone = normalize_phone(self.telephone)
        if self.whatsapp:
            self.whatsapp = normalize_phone(self.whatsapp)