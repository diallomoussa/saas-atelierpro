"""Formulaires d'authentification."""

from __future__ import annotations

from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordResetForm,
    UserCreationForm,
)
from django.core.exceptions import ValidationError
from django.forms.models import construct_instance
from apps.core.forms import BootstrapFormMixin
from apps.accounts.models import User
from apps.core.widgets import PhotoInput


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    """Formulaire de login : force la minuscule sur l'email.

    Vérifie aussi que l'atelier de l'utilisateur n'est pas suspendu.
    """

    username = forms.EmailField(
        label="Adresse email",
        widget=forms.EmailInput(
            attrs={"autofocus": True, "autocomplete": "email"}
        ),
    )

    def clean_username(self) -> str:
        return self.cleaned_data["username"].strip().lower()

    def confirm_login_allowed(self, user) -> None:
        super().confirm_login_allowed(user)
        tenant = getattr(user, "tenant", None)
        if tenant is not None:
            from apps.tenants.models import Tenant

            if tenant.status == Tenant.Status.SUSPENDED:
                raise ValidationError(
                    "Votre atelier est actuellement suspendu. "
                    "Contactez le support AtelierPro pour plus d'informations.",
                    code="tenant_suspended",
                )
            if tenant.status == Tenant.Status.CANCELLED:
                raise ValidationError(
                    "Votre atelier a été résilié. Contactez le support AtelierPro.",
                    code="tenant_cancelled",
                )


class AtelierProPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(
        label="Adresse email",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    def clean_email(self) -> str:
        return self.cleaned_data["email"].strip().lower()


class AtelierSignupForm(BootstrapFormMixin, UserCreationForm):
    """Formulaire d'inscription publique d'un atelier."""

    atelier_name = forms.CharField(
        label="Nom de l'atelier",
        max_length=150,
        widget=forms.TextInput(attrs={"placeholder": "Ex. Atelier Élégance"}),
    )
    atelier_phone = forms.CharField(
        label="Téléphone de l'atelier (optionnel)",
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "+223 70 00 00 00"}),
    )
    first_name = forms.CharField(
        label="Prénom",
        max_length=80,
        widget=forms.TextInput(attrs={"autocomplete": "given-name"}),
    )
    last_name = forms.CharField(
        label="Nom",
        max_length=80,
        widget=forms.TextInput(attrs={"autocomplete": "family-name"}),
    )
    email = forms.EmailField(
        label="Adresse email",
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(
                "Un compte avec cette adresse email existe déjà."
            )
        return email

    def _post_clean(self) -> None:
        """Validation post-nettoyage adaptée à l'inscription publique."""
        opts = self._meta
        exclude = self._get_validation_exclusions()
        self.instance = construct_instance(
            self, self.instance, opts.fields, exclude
        )

        password = self.cleaned_data.get("password2")
        if password:
            try:
                password_validation.validate_password(
                    password, self.instance
                )
            except ValidationError as error:
                self.add_error("password2", error)

class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    """Édition du profil utilisateur (identité + avatar)."""

    class Meta:
        model = User
        fields = ("first_name", "last_name", "phone", "photo")
        widgets = {
            "phone": forms.TextInput(attrs={"placeholder": "+223 70 00 00 00"}),
        }
        labels = {
            "photo": "Photo de profil",
        }

class ProfileEditForm(BootstrapFormMixin, forms.ModelForm):
    """Édition du profil utilisateur connecté."""

    class Meta:
        model = User
        fields = ("first_name", "last_name", "phone", "photo")
        widgets = {
            "photo": PhotoInput(),
        }

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        # Vérifier que l'email n'est pas déjà utilisé par un autre user
        qs = User.objects.filter(email__iexact=email)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Un compte avec cet email existe déjà.")
        return email

# ============================================================
# Formulaires gestion utilisateurs (v1.4.0)
# ============================================================

class UserCreateForm(BootstrapFormMixin, forms.ModelForm):
    """Creation d'un utilisateur par owner/manager (invitation email)."""

    class Meta:
        model = User
        fields = ["email", "first_name", "last_name", "role"]

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        # Injecte le tenant dans l'instance AVANT que is_valid() ne lance
        # User.clean(), sinon la validation modele echoue car tenant_id est None.
        if tenant is not None:
            self.instance.tenant = tenant
        choices = [
            (value, label)
            for value, label in User.Role.choices
            if value != User.Role.SAAS_ADMIN
        ]
        self.fields["role"].choices = choices
        self.fields["role"].initial = User.Role.COUTURIER
        self.fields["email"].help_text = "L'invitation sera envoyee a cette adresse."
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if not email:
            raise forms.ValidationError("Email obligatoire.")
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Cet email est deja utilise.")
        return email
