"""Modèle ReadyToWearItem — Article prêt-à-porter d'un atelier."""

from __future__ import annotations

from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from apps.core.models import TenantAwareModel


class ReadyToWearItem(TenantAwareModel):
    """Article prêt-à-porter exposé sur la vitrine publique d'un atelier.

    Chaque article appartient à un atelier et apparaît sur sa vitrine
    publique accessible via /boutique/<tenant-slug>/.

    Le slug est unique par tenant (pas globalement), auto-généré à partir
    du nom. Si deux articles ont le même nom dans le même atelier, un suffixe
    numérique est ajouté (article, article-2, article-3…).
    """

    class Category(models.TextChoices):
        BOUBOU = "boubou", "Boubou"
        ROBE = "robe", "Robe"
        CHEMISE = "chemise", "Chemise"
        PANTALON = "pantalon", "Pantalon"
        ENSEMBLE = "ensemble", "Ensemble"
        ACCESSOIRE = "accessoire", "Accessoire"
        AUTRE = "autre", "Autre"

    name = models.CharField("nom", max_length=150)
    slug = models.SlugField("slug", max_length=180, blank=True, db_index=True)
    description = models.TextField("description", blank=True)
    image = models.ImageField(
        "photo principale",
        upload_to="catalog/items/%Y/%m/",
        help_text="La photo qui apparaîtra sur la vitrine.",
    )
    price = models.DecimalField(
        "prix (FCFA)",
        max_digits=12,
        decimal_places=2,
        help_text="Prix de vente en FCFA.",
    )
    category = models.CharField(
        "catégorie",
        max_length=20,
        choices=Category.choices,
        default=Category.AUTRE,
        db_index=True,
    )
    is_available = models.BooleanField(
        "disponible",
        default=True,
        db_index=True,
        help_text="Décochez si l'article est épuisé. Il restera visible mais grisé.",
    )
    is_active = models.BooleanField(
        "visible sur la vitrine",
        default=True,
        db_index=True,
        help_text="Décochez pour masquer totalement l'article de la vitrine.",
    )
    is_featured = models.BooleanField(
        "à la une",
        default=False,
        db_index=True,
        help_text="Les articles à la une apparaissent en premier sur la vitrine.",
    )
    tags = models.CharField(
        "tags",
        max_length=200,
        blank=True,
        help_text="Mots-clés séparés par des virgules (ex. wax, brodé, cérémonie).",
    )

    class Meta:
        verbose_name = "article prêt-à-porter"
        verbose_name_plural = "articles prêt-à-porter"
        ordering = ["-is_featured", "-created_at"]
        unique_together = [("tenant", "slug")]
        indexes = [
            models.Index(fields=["tenant", "is_active", "is_featured"]),
            models.Index(fields=["tenant", "category"]),
        ]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:180] or "article"
            slug = base
            counter = 1
            # Slug unique par tenant
            while ReadyToWearItem.all_objects.filter(
                tenant=self.tenant, slug=slug
            ).exclude(pk=self.pk).exists():
                counter += 1
                slug = f"{base}-{counter}"
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self) -> str:
        """URL de la fiche publique de l'article."""
        return reverse(
            "catalog:public_item",
            kwargs={"tenant_slug": self.tenant.slug, "item_slug": self.slug},
        )

    def get_dashboard_url(self) -> str:
        """URL de la fiche côté dashboard (édition)."""
        return reverse("catalog:item_update", kwargs={"pk": self.pk})

    @property
    def tags_list(self) -> list[str]:
        """Retourne la liste des tags (séparés par virgules)."""
        if not self.tags:
            return []
        return [t.strip() for t in self.tags.split(",") if t.strip()]

    @property
    def is_new(self) -> bool:
        """Marque les articles ajoutés dans les 7 derniers jours."""
        if not self.created_at:
            return False
        delta = timezone.now() - self.created_at
        return delta.days < 7