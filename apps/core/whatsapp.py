"""Helpers WhatsApp — génération de liens wa.me (gratuit, sans API).

Le lien https://wa.me/<numéro>?text=<message> ouvre l'app WhatsApp
du destinataire, pré-rempli avec le message. Aucune API, aucun compte
Meta Business, aucun coût par message.

Les numéros sont normalisés au format international (indicatif pays
inclus, sans '+'). Si l'atelier est au Mali et que le numéro client
est saisi sans indicatif ("70 12 34 56"), on ajoute +223.

L'indicatif par défaut est déduit du fuseau horaire du Tenant
(donnée déjà présente dans TenantSettings.timezone).
"""

from __future__ import annotations

import re
from urllib.parse import quote


# Mapping timezone → indicatif pays (Afrique de l'Ouest francophone)
TIMEZONE_TO_COUNTRY_CODE = {
    "Africa/Bamako": "223",       # Mali
    "Africa/Dakar": "221",         # Sénégal
    "Africa/Abidjan": "225",       # Côte d'Ivoire
    "Africa/Ouagadougou": "226",   # Burkina Faso
    "Africa/Conakry": "224",       # Guinée
    "Africa/Lome": "228",          # Togo
    "Africa/Cotonou": "229",       # Bénin
    "Africa/Niamey": "227",        # Niger
}

DEFAULT_COUNTRY_CODE = "223"  # Mali par défaut


def get_default_country_code(tenant) -> str:
    """Retourne l'indicatif pays à utiliser pour un tenant donné.

    Déduit depuis TenantSettings.timezone. Fallback : 223 (Mali).
    """
    if tenant is None:
        return DEFAULT_COUNTRY_CODE
    try:
        tz = tenant.tenant_settings.timezone
    except AttributeError:
        return DEFAULT_COUNTRY_CODE
    return TIMEZONE_TO_COUNTRY_CODE.get(tz, DEFAULT_COUNTRY_CODE)


def normalize_phone(phone: str | None, default_cc: str = DEFAULT_COUNTRY_CODE) -> str:
    """Normalise un numéro de téléphone en format international sans '+'.

    Règles :
      - Garde uniquement les chiffres.
      - Si le numéro commence par "00" (indicatif international), les
        supprime.
      - Si le numéro est plus court que 9 chiffres, ajoute l'indicatif
        par défaut (ex. 70 12 34 56 → 22370123456).
      - Si le numéro a déjà l'indicatif (>= 11 chiffres), le garde tel quel.

    Exemples (default_cc=223) :
      "+223 70 12 34 56"   → "22370123456"
      "00223 70 12 34 56"  → "22370123456"
      "70 12 34 56"        → "22370123456"
      "070123456"          → "22370123456"  (le 0 initial est préservé, 9 chiffres)
      "22370123456"        → "22370123456"
      ""                   → ""
    """
    if not phone:
        return ""

    digits = re.sub(r"\D", "", str(phone))

    if not digits:
        return ""

    # Gérer le préfixe international "00"
    if digits.startswith("00"):
        digits = digits[2:]

    # Si le numéro est trop court, ajouter l'indicatif par défaut
    if len(digits) < 9:
        digits = default_cc + digits
    elif len(digits) < 11 and not digits.startswith(default_cc):
        # Numéro local sans indicatif (ex. 9 chiffres au Mali : 70123456x)
        # On ajoute l'indicatif par défaut
        if len(digits) <= 10:
            digits = default_cc + digits

    return digits


def build_whatsapp_link(
    phone: str | None,
    message: str = "",
    default_cc: str = DEFAULT_COUNTRY_CODE,
) -> str:
    """Construit un lien wa.me complet.

    Retourne une URL comme :
      https://wa.me/22370123456?text=Bonjour%20Fatou

    Retourne une chaîne vide si le numéro est invalide.
    """
    normalized = normalize_phone(phone, default_cc)
    if not normalized:
        return ""

    url = f"https://wa.me/{normalized}"
    if message:
        url += f"?text={quote(message)}"
    return url


def build_share_link(message: str) -> str:
    """Construit un lien de partage WhatsApp (sans destinataire).

    Utilise https://wa.me/?text=... — ouvre WhatsApp et laisse
    l'utilisateur choisir un destinataire.

    Retourne une chaîne vide si le message est vide.
    """
    if not message:
        return ""
    return f"https://wa.me/?text={quote(message)}"

# ============================================================
# Messages WhatsApp pré-remplis (Feature 2 - v1.2.0)
# ============================================================

DEFAULT_MESSAGE_ORDER_READY = (
    "Bonjour {prenom}, votre commande {ref} est pr\u00eate. "
    "Vous pouvez venir la retirer. \u2014 {boutique}"
)
DEFAULT_MESSAGE_BALANCE_REMINDER = (
    "Bonjour {prenom}, il reste {solde} FCFA \u00e0 r\u00e9gler sur la commande {ref}. "
    "Merci. \u2014 {boutique}"
)
DEFAULT_MESSAGE_ORDER_CONFIRMED = (
    "Bonjour {prenom}, votre commande {ref} est confirm\u00e9e. "
    "Acompte re\u00e7u : {acompte} FCFA. \u2014 {boutique}"
)


def render_template_message(template: str, context: dict) -> str:
    """Remplace {cle} par context[cle] dans template. Ignore les cl\u00e9s absentes."""
    result = template or ""
    for key, value in context.items():
        result = result.replace("{" + key + "}", str(value))
    return result


def _order_message_context(order) -> dict:
    """Construit le dict de variables depuis une Order."""
    client = order.client
    prenom = getattr(client, "prenom", "") or ""
    return {
        "prenom": prenom,
        "nom": getattr(client, "nom", "") or "",
        "ref": order.reference,
        "solde": f"{order.balance_due:.0f}",
        "acompte": f"{order.advance_amount:.0f}",
        "boutique": order.tenant.name if order.tenant else "AtelierPro",
        "date_livraison": (
            order.delivery_date.strftime("%d/%m/%Y")
            if order.delivery_date else ""
        ),
    }


def build_order_whatsapp_url(order, kind: str) -> str:
    """Retourne l'URL wa.me pour un message pr\u00e9-rempli.

    kind \u2208 {"ready", "balance", "confirmed"}.
    """
    if not order or not order.client or not order.client.whatsapp:
        return ""

    settings_obj = getattr(order.tenant, "tenant_settings", None)
    phone = order.client.whatsapp

    if kind == "ready":
        template = (settings_obj.message_order_ready if settings_obj else "") or DEFAULT_MESSAGE_ORDER_READY
    elif kind == "balance":
        template = (settings_obj.message_balance_reminder if settings_obj else "") or DEFAULT_MESSAGE_BALANCE_REMINDER
    elif kind == "confirmed":
        template = (settings_obj.message_order_confirmed if settings_obj else "") or DEFAULT_MESSAGE_ORDER_CONFIRMED
    else:
        return ""

    message = render_template_message(template, _order_message_context(order))
    default_cc = get_default_country_code(order.tenant) if order.tenant else DEFAULT_COUNTRY_CODE
    return build_whatsapp_link(phone, message, default_cc=default_cc)
