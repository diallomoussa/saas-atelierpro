"""Template tags pour les liens WhatsApp.

Usage dans les templates :

    {% load whatsapp_tags %}

    {# Contacter un client #}
    <a href="{{ client.telephone|wa_link:'Bonjour, votre commande est prête.' }}">
        Contacter sur WhatsApp
    </a>

    {# Partager un article #}
    <a href="{% wa_share 'Découvrez notre article : '|add:article_url %}">
        Partager
    </a>

Le pays par défaut (indicatif) est déduit automatiquement du tenant
courant (via request.tenant et son timezone).
"""

from __future__ import annotations

from django import template

from apps.core.context import get_current_tenant
from apps.core.whatsapp import (
    build_share_link,
    build_whatsapp_link,
    get_default_country_code,
)

register = template.Library()


@register.filter(name="wa_link")
def wa_link(phone, message: str = "") -> str:
    """Filtre : génère un lien wa.me pour un numéro.

    Utilise l'indicatif pays du tenant courant (déduit du timezone).
    """
    if not phone:
        return ""
    tenant = get_current_tenant()
    cc = get_default_country_code(tenant)
    return build_whatsapp_link(str(phone), str(message or ""), cc)


@register.simple_tag(name="wa_share")
def wa_share(message: str) -> str:
    """Tag : génère un lien de partage WhatsApp (destinataire libre)."""
    return build_share_link(str(message or ""))