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

from apps.accounts.models import User


class LoginForm(AuthenticationForm):
    """Formulaire de login : force la minuscule sur l'email."""

    username = forms.EmailField(
        label="Adresse email",
        widget=forms.EmailInput(
            attrs={"autofocus": True, "autocomplete": "email"}
        ),
    )

    def clean_username(self) -> str:
        return self.cleaned_data["username"].strip().lower()


class AtelierProPasswordResetForm(PasswordResetForm):
    """Formulaire de réinitialisation : force la minuscule sur l'email."""

    email = forms.EmailField(
        label="Adresse email",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    def clean_email(self) -> str:
        """Normalise l'email et vérifie qu'il n'est pas déjà utilisé.

        Le ModelForm Django standard détecte les doublons via
        `validate_unique()` appelé dans `_post_clean`. Comme nous avons
        surchargé `_post_clean` (pour contourner l'invariant métier
        `User.tenant` qui n'est pas encore défini), cette vérification
        n'est plus automatique : nous la faisons explicitement ici,
        de façon insensible à la casse pour être cohérent avec
        `UserManager.get_by_natural_key`.
        """
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(
                "Un compte avec cette adresse email existe déjà."
            )
        return email


class AtelierSignupForm(UserCreationForm):
    """Formulaire d'inscription publique d'un atelier.

    Crée un User propriétaire et son atelier via le service
    `register_atelier`. Les champs `password1` / `password2` sont fournis
    par `UserCreationForm` (validation Django standard).

    `_post_clean` est surchargée pour éviter l'appel à
    `self.instance.full_clean()` : le modèle `User` impose qu'un
    utilisateur d'atelier ait un `tenant`, or le tenant est créé APRÈS
    la validation du formulaire (dans le service `register_atelier`).
    La validation de cette règle est donc déléguée au service.
    """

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
        """Normalise l'email et vérifie qu'il n'est pas déjà utilisé.

        Le ModelForm Django standard détecte les doublons via
        `validate_unique()` appelé dans `_post_clean`. Comme nous avons
        surchargé `_post_clean` (pour contourner l'invariant métier
        `User.tenant` qui n'est pas encore défini), cette vérification
        n'est plus automatique : nous la faisons explicitement ici,
        de façon insensible à la casse pour être cohérent avec
        `UserManager.get_by_natural_key`.
        """
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(
                "Un compte avec cette adresse email existe déjà."
            )
        return email

    def _post_clean(self) -> None:
        """Validation post-nettoyage adaptée à l'inscription publique.

        Comportement :
          - Construit l'instance User à partir des données du formulaire
            (nécessaire pour `UserAttributeSimilarityValidator` qui
            inspecte email/prénom/nom).
          - Ne PAS appeler `self.instance.full_clean()`, qui déclencherait
            `User.clean()` et échouerait car `tenant` n'est pas encore
            défini (il est créé par `register_atelier` après validation).
          - Valide explicitement le mot de passe comme le fait Django.
        """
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