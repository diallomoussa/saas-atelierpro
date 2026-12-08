"""Template tags pour les meta tags SEO et JSON-LD."""

from __future__ import annotations

import json

from django import template
from django.utils.html import strip_tags

register = template.Library()


@register.simple_tag
def og_title(value: str | None, fallback: str = "AtelierPro") -> str:
    """Titre pour Open Graph (limité à 60 caractères, espaces normalisés)."""
    text = strip_tags(value or fallback).strip()
    return text[:60] if text else fallback


@register.simple_tag
def meta_description(value: str | None, fallback: str = "") -> str:
    """Description meta (160 caractères max)."""
    text = strip_tags(value or fallback).strip()
    if not text:
        return ""
    return text[:157] + "..." if len(text) > 160 else text


@register.simple_tag
def og_image(image_field, fallback_url: str = "") -> str:
    """URL absolue de l'image pour Open Graph."""
    if image_field and hasattr(image_field, "url"):
        return image_field.url
    return fallback_url

@register.simple_tag
def json_ld_product(item, tenant) -> str:
    """JSON-LD Product Schema pour la fiche produit.

    Retourne du JSON brut (mark_safe) avec échappement XSS des caractères
    `<`, `>` et `&` pour éviter toute injection dans le <script>.
    """
    if not item:
        return ""

    from django.urls import reverse
    from django.utils.safestring import mark_safe

    detail_path = reverse("catalog:public_detail", args=[tenant.slug, item.pk])

    image_url = ""
    if item.primary_image:
        image_url = item.primary_image.url

    brand = {"@type": "Brand", "name": item.brand or tenant.name}

    if item.is_on_promotion:
        price = f"{item.promotional_price:.0f}"
    else:
        price = f"{item.price:.0f}"

    availability = (
        "https://schema.org/InStock"
        if item.is_purchasable
        else "https://schema.org/OutOfStock"
    )

    data = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": item.name,
        "description": strip_tags(item.description or "")[:500],
        "image": image_url,
        "sku": item.slug,
        "brand": brand,
        "category": item.get_category_display(),
        "offers": {
            "@type": "Offer",
            "url": detail_path,
            "priceCurrency": "XOF",
            "price": price,
            "availability": availability,
            "seller": {"@type": "Organization", "name": tenant.name},
        },
    }

    json_str = json.dumps(data, ensure_ascii=False, indent=None)
    # Échapper les caractères dangereux dans <script> (sécurité XSS)
    json_str = (
        json_str.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )
    return mark_safe(json_str)