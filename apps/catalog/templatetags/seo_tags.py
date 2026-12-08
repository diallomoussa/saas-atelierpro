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

    Éligible Google Rich Results : affiche prix, stock, marque.
    """
    if not item:
        return ""

    from django.urls import reverse

    # URL absolue de la fiche
    detail_path = reverse("catalog:public_detail", args=[tenant.slug, item.pk])

    # Image principale
    image_url = ""
    if item.primary_image:
        image_url = item.primary_image.url

    # Marque
    brand = {"@type": "Brand", "name": item.brand or tenant.name}

    # Prix et disponibilité
    if item.is_on_promotion:
        price = str(item.promotional_price)
    else:
        price = str(item.price)

    if item.is_purchasable:
        availability = "https://schema.org/InStock"
    else:
        availability = "https://schema.org/OutOfStock"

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

    return json.dumps(data, ensure_ascii=False, indent=None)