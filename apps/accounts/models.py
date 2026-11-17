"""Modèle User personnalisé pour AtelierPro."""

from __future__ import annotations

import uuid

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.accounts.managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    """Utilisateur d'un atelier, ou super-administrateur du SaaS.

    - `tenant` est NULL pour les super-admins SaaS (role=saas_admin).
    - `tenant` est obligatoire pour tous les autres rôles (validé en clean()).
    - L'email est l'identifiant unique de connexion.
    """

    class Role(models.TextChoices):
        OWNER = "owner", "Propriétaire"
        MANAGER = "manager", "Manager"
        COUTURIER = "couturier", "Couturier"
        CAISSIER = "caissier", "Caissier"
        READONLY = "readonly", "Lecture seule"
        SAAS_ADMIN = "saas_admin", "Administrateur SaaS"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="users",
        null=True,
        blank=True,
        verbose_name="atelier",
        help_text="Laisser vide pour un administrateur SaaS.",
    )

    email = models.EmailField("adresse email", unique=True)
    first_name = models.CharField("prénom", max_length=80)
    last_name = models.CharField("nom", max_length=80)
    phone = models.CharField("téléphone", max_length=30, blank=True)
    photo = models.ImageField(
        "photo de profil", 
        upload_to="users/avatars/", 
        blank=True, 
        null=True,
        help_text="Optionnel. Apparaît dans la barre de navigation."
    )

    role = models.CharField(
        "rôle",
        max_length=20,
        choices=Role.choices,
        default=Role.COUTURIER,
        db_index=True,
    )

    is_active = models.BooleanField("actif", default=True)
    is_staff = models.BooleanField(
        "accès admin",
        default=False,
        help_text="Autorise l'accès à l'interface d'administration Django.",
    )

    date_joined = models.DateTimeField("inscrit le", default=timezone.now)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        verbose_name = "utilisateur"
        verbose_name_plural = "utilisateurs"
        ordering = ["last_name", "first_name"]
        indexes = [
            models.Index(fields=["tenant", "role"]),
        ]

    def __str__(self) -> str:
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name or self.email

    def clean(self) -> None:
        super().clean()
        # Cohérence tenant / rôle
        if self.role == self.Role.SAAS_ADMIN and self.tenant_id is not None:
            raise ValidationError(
                "Un administrateur SaaS ne peut pas être rattaché à un atelier."
            )
        if self.role != self.Role.SAAS_ADMIN and self.tenant_id is None:
            raise ValidationError(
                "Un utilisateur d'atelier doit être rattaché à un atelier."
            )

    @property
    def is_saas_admin(self) -> bool:
        return self.role == self.Role.SAAS_ADMIN or self.is_superuser

    @property
    def is_tenant_admin(self) -> bool:
        return self.role in {self.Role.OWNER, self.Role.MANAGER}

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip() or self.email