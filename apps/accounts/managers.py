"""Manager personnalisé pour le modèle User."""

from __future__ import annotations

from django.contrib.auth.base_user import BaseUserManager


class UserManager(BaseUserManager):
    """Manager pour le modèle User.

    - Normalise l'email en minuscules à la création.
    - Lookup insensible à la casse pour le login (get_by_natural_key).
    - create_user / create_superuser avec validations.
    """

    use_in_migrations = True

    def _normalize_email(self, email: str | None) -> str:
        if not email:
            raise ValueError("L'adresse email est obligatoire.")
        return self.normalize_email(email).lower()

    def create_user(self, email, password=None, **extra_fields):
        """Crée un utilisateur standard."""
        email = self._normalize_email(email)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Crée un super-utilisateur SaaS (tenant=None)."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", "saas_admin")

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Un superutilisateur doit avoir is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Un superutilisateur doit avoir is_superuser=True.")

        return self.create_user(email, password, **extra_fields)

    def get_by_natural_key(self, username):
        """Recherche insensible à la casse (login par email)."""
        return self.get(**{f"{self.model.USERNAME_FIELD}__iexact": username})