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

# ============================================================
# Gestion des utilisateurs (v1.4.0)
# ============================================================

from django.contrib import messages
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import ListView
from django.views.generic.edit import CreateView


def _user_management_allowed(user):
    if not user.is_authenticated:
        return False
    return user.role in (User.Role.OWNER, User.Role.MANAGER)


def _send_invitation_email(request, user):
    """Genere un token password reset et envoie l'invitation par email."""
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    reset_path = reverse(
        "accounts:password_reset_confirm",
        kwargs={"uidb64": uidb64, "token": token},
    )
    reset_url = request.build_absolute_uri(reset_path)
    tenant_name = user.tenant.name if user.tenant_id else "AtelierPro"

    subject = f"Invitation a rejoindre {tenant_name} sur AtelierPro"
    body = (
        f"Bonjour {user.first_name},\n\n"
        f"Vous avez ete invite(e) a rejoindre l'atelier {tenant_name} sur AtelierPro.\n\n"
        f"Pour definir votre mot de passe et acceder a votre compte, cliquez sur ce lien :\n"
        f"{reset_url}\n\n"
        f"Ce lien est valable 3 jours. Si vous n'etes pas a l'origine de cette demande, ignorez cet email.\n\n"
        f"L'equipe AtelierPro"
    )

    send_mail(
        subject=subject,
        message=body,
        from_email="noreply@atelierpro.app",
        recipient_list=[user.email],
        fail_silently=False,
    )


class UserListView(ListView):
    """Liste des utilisateurs de l'atelier courant."""

    model = User
    template_name = "accounts/user_list.html"
    context_object_name = "users"
    paginate_by = 30

    def dispatch(self, request, *args, **kwargs):
        if not _user_management_allowed(request.user):
            messages.error(request, "Acces reserve aux proprietaires et managers.")
            return redirect("home")
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return (
            User.objects.filter(tenant=self.request.tenant)
            .order_by("-is_active", "last_name", "first_name")
        )


class UserCreateView(CreateView):
    """Creation d'un utilisateur avec invitation email (quota users)."""

    from apps.accounts.forms import UserCreateForm  # local import pour eviter cycles
    model = User
    form_class = UserCreateForm
    template_name = "accounts/user_form.html"

    def dispatch(self, request, *args, **kwargs):
        if not _user_management_allowed(request.user):
            messages.error(request, "Acces reserve aux proprietaires et managers.")
            return redirect("home")
        # Verifier le quota users
        from apps.tenants.services import check_quota
        allowed, message = check_quota(request.tenant, "users")
        if not allowed:
            messages.error(request, message)
            return redirect("tenants:subscription")
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        user = form.save(commit=False)
        user.tenant = self.request.tenant
        user.is_active = True
        user.set_unusable_password()
        user.save()

        try:
            _send_invitation_email(self.request, user)
            messages.success(
                self.request,
                f"Utilisateur {user.get_full_name()} cree. Invitation envoyee a {user.email}.",
            )
        except Exception as exc:
            messages.warning(
                self.request,
                f"Utilisateur cree mais l'invitation email a echoue : {exc}. "
                f"Utilisez 'Renvoyer l'invitation' pour reessayer.",
            )

        self.object = user
        return redirect("accounts:user_list")

    def get_success_url(self):
        return reverse("accounts:user_list")


class UserInviteView(View):
    """Renvoie l'invitation email pour un utilisateur existant."""

    def post(self, request, pk):
        if not _user_management_allowed(request.user):
            messages.error(request, "Acces reserve.")
            return redirect("home")

        user = get_object_or_404(User, pk=pk, tenant=request.tenant)
        try:
            _send_invitation_email(request, user)
            messages.success(request, f"Invitation renvoyee a {user.email}.")
        except Exception as exc:
            messages.error(request, f"Echec d'envoi : {exc}")
        return redirect("accounts:user_list")


class UserToggleActiveView(View):
    """Active/desactive un utilisateur (owner ne peut pas se desactiver lui-meme)."""

    def post(self, request, pk):
        if not _user_management_allowed(request.user):
            messages.error(request, "Acces reserve.")
            return redirect("home")

        user = get_object_or_404(User, pk=pk, tenant=request.tenant)
        if user == request.user:
            messages.error(request, "Vous ne pouvez pas vous desactiver vous-meme.")
            return redirect("accounts:user_list")
        if user.role == User.Role.OWNER and request.user.role != User.Role.OWNER:
            messages.error(request, "Seul un proprietaire peut desactiver un autre proprietaire.")
            return redirect("accounts:user_list")

        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        state = "active" if user.is_active else "desactive"
        messages.success(request, f"{user.get_full_name()} est maintenant {state}.")
        return redirect("accounts:user_list")
