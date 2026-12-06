"""Modèle ReadyToWearItem — Article prêt-à-porter d'un atelier."""

from __future__ import annotations

from django.db import models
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

    Note : les méthodes `get_absolute_url()` et `get_dashboard_url()` sont
    ajoutées respectivement dans les sous-étapes 2 et 3, quand les routes
    correspondantes seront créées.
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
    stock_quantity = models.IntegerField(
        "quantité en stock",
        default=0,
        help_text="Nombre d'exemplaires disponibles. Peut être négatif (overbooking toléré).",
    )
    stock_alert_threshold = models.IntegerField(
        "seuil d'alerte",
        default=0,
        help_text="Afficher une alerte quand le stock passe sous ce seuil.",
    )
    last_stock_updated_at = models.DateTimeField(
        "stock mis à jour le",
        null=True,
        blank=True,
        editable=False,
    )
    last_stock_updated_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="ready_to_wear_stock_updates",
        verbose_name="stock mis à jour par",
    )

    @property
    def primary_image(self):
        """Retourne l'image principale : custom si définie, sinon le champ image historique."""
        custom = self.gallery_images.filter(is_primary=True).first()
        if custom:
            return custom.image
        if self.image:
            return self.image
        return None

    @property
    def all_images(self):
        """Retourne toutes les images (image principale + galerie)."""
        from itertools import chain
        primary = self.gallery_images.filter(is_primary=True)
        others = self.gallery_images.filter(is_primary=False).order_by("order", "id")
        return list(chain(primary, others))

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

    def get_dashboard_url(self) -> str:
        """URL de la fiche côté dashboard (édition)."""
        from django.urls import reverse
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
    @property
    def is_low_stock(self) -> bool:
        """True si le stock est sous le seuil d'alerte (>0)."""
        return (
            self.stock_alert_threshold > 0
            and self.stock_quantity <= self.stock_alert_threshold
        )

    @property
    def is_out_of_stock(self) -> bool:
        """True si le stock physique est à 0 ou négatif."""
        return self.stock_quantity <= 0

    @property
    def is_purchasable(self) -> bool:
        """État combiné pour l'affichage : visible ET disponible."""
        return self.is_active and self.is_available and not self.is_out_of_stock

class ReadyToWearImage(TenantAwareModel):
    """Image additionnelle pour un article prêt-à-porter."""

    item = models.ForeignKey(
        ReadyToWearItem,
        on_delete=models.CASCADE,
        related_name="gallery_images",
        verbose_name="article",
    )
    image = models.ImageField(
        "image",
        upload_to="catalog/items/gallery/",
        help_text="Recommandé : 1200×1200 px, max 5 Mo.",
    )
    is_primary = models.BooleanField(
        "image principale",
        default=False,
        help_text="Cocher pour utiliser cette image en couverture.",
    )
    order = models.PositiveIntegerField("ordre", default=0)

    class Meta:
        verbose_name = "image d'article"
        verbose_name_plural = "images d'articles"
        ordering = ["-is_primary", "order", "id"]

    def __str__(self) -> str:
        tag = " (principale)" if self.is_primary else ""
        return f"{self.item.name} — Image {self.pk or '?'}{tag}"

    def save(self, *args, **kwargs):
        if self.item_id and not self.tenant_id:
            self.tenant_id = self.item.tenant_id
        super().save(*args, **kwargs)

class ReadyToWearSale(TenantAwareModel):
    """Vente directe d'un article prêt-à-porter.

    Une vente n'est pas liée à une commande sur mesure : c'est une
    transaction de comptoir. Elle est intégrée au journal de caisse
    et au CA global du dashboard via les services adaptés.
    """

    class PaymentMethod(models.TextChoices):
        # Aligné sur Payment.Method de apps.payments (duplication volontaire
        # pour éviter un couplage inter-apps au niveau des modèles).
        CASH = "cash", "Espèces"
        MOBILE_MONEY = "mobile_money", "Mobile Money"
        BANK = "bank", "Virement bancaire"
        OTHER = "other", "Autre"

    reference = models.CharField("référence", max_length=30, db_index=True)
    item = models.ForeignKey(
        ReadyToWearItem,
        on_delete=models.PROTECT,
        related_name="sales",
        verbose_name="article",
    )
    quantity = models.PositiveIntegerField("quantité", default=1)
    client = models.ForeignKey(
        "clients.Client",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ready_to_wear_sales",
        verbose_name="client",
        help_text="Optionnel : laisser vide pour une vente comptoir.",
    )
    unit_price = models.DecimalField(
        "prix unitaire (FCFA)",
        max_digits=12,
        decimal_places=2,
        help_text="Peut être modifié (négociation).",
    )
    total_price = models.DecimalField(
        "montant total (FCFA)",
        max_digits=12,
        decimal_places=2,
        editable=False,
    )
    payment_method = models.CharField(
        "mode de paiement",
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH,
    )
    sale_date = models.DateField("date", default=timezone.localdate)
    sold_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ready_to_wear_sales_made",
        verbose_name="vendu par",
    )
    notes = models.TextField("notes", blank=True)

    class Meta:
        verbose_name = "vente prêt-à-porter"
        verbose_name_plural = "ventes prêt-à-porter"
        ordering = ["-sale_date", "-id"]
        unique_together = [("tenant", "reference")]
        indexes = [
            models.Index(fields=["tenant", "sale_date"]),
            models.Index(fields=["tenant", "item"]),
        ]

    def __str__(self) -> str:
        return f"{self.reference} — {self.item.name} ×{self.quantity}"

    def save(self, *args, **kwargs):
        # Propagation du tenant depuis l'article
        if self.item_id and not self.tenant_id:
            self.tenant_id = self.item.tenant_id
        # Calcul du total (immuable, pas de recalcul ultérieur)
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)

    @property
    def client_display(self) -> str:
        if self.client_id:
            return self.client.get_full_name()
        return "Vente comptoir"