"""Sitemap XML pour la vitrine publique."""

from __future__ import annotations

from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.catalog.models import Collection, ReadyToWearItem
from apps.tenants.models import Tenant


class ProductSitemap(Sitemap):
    """Tous les produits publics de tous les tenants."""

    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return ReadyToWearItem.all_objects.filter(
            is_active=True, is_deleted=False
        ).order_by("-updated_at")

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse(
            "catalog:public_detail", args=[obj.tenant.slug, obj.pk]
        )


class CollectionSitemap(Sitemap):
    """Toutes les collections publiques."""

    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return Collection.all_objects.filter(
            is_active=True, is_deleted=False
        ).order_by("-updated_at")

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse(
            "catalog:public_collection_detail", args=[obj.tenant.slug, obj.slug]
        )


class TenantHomeSitemap(Sitemap):
    """Pages d'accueil de chaque boutique."""

    changefreq = "daily"
    priority = 1.0

    def items(self):
        return Tenant.objects.exclude(status=Tenant.Status.CANCELLED)

    def location(self, obj):
        return reverse("catalog:public_home", args=[obj.slug])