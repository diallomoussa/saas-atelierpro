"""Template tags pour le rendu des images produits."""

from __future__ import annotations

from django import template

from apps.catalog.utils import get_srcset

register = template.Library()


@register.simple_tag
def responsive_srcset(image_field) -> str:
    """Retourne la valeur `srcset` HTML pour une image.

    Usage :
        {% load catalog_tags %}
        <img src="{{ item.primary_image.url }}"
             srcset="{% responsive_srcset item.primary_image %}"
             sizes="(max-width: 640px) 100vw, (max-width: 1200px) 50vw, 25vw"
             loading="lazy">
    """
    return get_srcset(image_field)