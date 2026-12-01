"""Vues d'authentification et de profil."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import FormView, TemplateView

from apps.accounts.forms import (
    AtelierProPasswordResetForm,
    AtelierSignupForm,
    LoginForm,
    ProfileEditForm,
)
from apps.accounts.models import User
from apps.tenants.services import register_atelier
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import UpdateView
from apps.accounts.forms import AtelierProPasswordResetForm, AtelierSignupForm, LoginForm, ProfileForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import TemplateView, UpdateView

class AtelierProLoginView(LoginView):
    """Connexion : email + mot de passe."""

    template_name = "auth/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


class AtelierProLogoutView(LogoutView):
    """Déconnexion."""

    template_name = "auth/logout.html"
    next_page = reverse_lazy("accounts:login")


class AtelierProPasswordResetView(PasswordResetView):
    template_name = "auth/password_reset_form.html"
    form_class = AtelierProPasswordResetForm
    email_template_name = "auth/password_reset_email.txt"
    subject_template_name = "auth/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")


class AtelierProPasswordResetDoneView(PasswordResetDoneView):
    template_name = "auth/password_reset_done.html"


class AtelierProPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "auth/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")


class AtelierProPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "auth/password_reset_complete.html"


class ProfileView(LoginRequiredMixin, TemplateView):
    """Affichage premium du profil utilisateur (lecture seule)."""

    template_name = "auth/profile.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Mon profil"
        user = self.request.user

        # Statistiques (uniquement pour les utilisateurs d'atelier)
        if user.tenant:
            from apps.clients.models import Client
            from apps.notifications.models import Notification
            from apps.orders.models import Order

            ctx["stat_commandes"] = Order.objects.filter(is_deleted=False).count()
            ctx["stat_clients"] = Client.objects.filter(is_deleted=False).count()
            ctx["stat_notifications"] = Notification.objects.filter(
                recipient=user, is_read=False, is_deleted=False
            ).count()
            ctx["recent_activity"] = Notification.objects.filter(
                recipient=user, is_deleted=False
            ).order_by("-created_at")[:5]
        else:
            ctx["stat_commandes"] = 0
            ctx["stat_clients"] = 0
            ctx["stat_notifications"] = 0
            ctx["recent_activity"] = []

        return ctx


class ProfileEditView(LoginRequiredMixin, UpdateView):
    """Édition du profil utilisateur (formulaire)."""

    model = User
    form_class = ProfileForm
    template_name = "auth/profile_edit.html"
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        from django.contrib import messages
        messages.success(self.request, "Profil mis à jour.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Modifier mon profil"
        return ctx

class SignupView(FormView):
    """Inscription publique d'un atelier."""

    template_name = "auth/signup.html"
    form_class = AtelierSignupForm
    success_url = reverse_lazy("home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        from django.db import IntegrityError

        try:
            tenant, user, subscription = register_atelier(
                atelier_name=form.cleaned_data["atelier_name"],
                owner_email=form.cleaned_data["email"],
                owner_password=form.cleaned_data["password1"],
                owner_first_name=form.cleaned_data["first_name"],
                owner_last_name=form.cleaned_data["last_name"],
                atelier_phone=form.cleaned_data.get("atelier_phone", ""),
            )
        except ValueError as exc:
            form.add_error(None, str(exc))
            return self.form_invalid(form)
        except IntegrityError:
            # Deux inscriptions concurrentes avec le même email :
            # l'une passe, l'autre échoue sur la contrainte unique.
            # La transaction atomic de register_atelier a déjà annulé
            # la création du Tenant orphelin.
            form.add_error(
                "email",
                "Un compte avec cette adresse email existe déjà.",
            )
            return self.form_invalid(form)

        login(self.request, user)
        messages.success(
            self.request,
            f"Bienvenue, {user.first_name} ! Votre atelier « {tenant.name} » "
            f"a été créé. Essai gratuit de 14 jours activé.",
        )
        return super().form_valid(form)


class ProfileEditView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = ProfileEditForm
    template_name = "auth/profile_edit.html"
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        from django.contrib import messages
        messages.success(self.request, "Profil mis à jour.")
        return super().form_valid(form)