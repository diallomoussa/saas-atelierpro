"""Modèle ReadyToWearItem — Article prêt-à-porter d'un atelier."""

from __future__ import annotations
from decimal import Decimal

from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from apps.core.models import TenantAwareModel

class Subcategory(TenantAwareModel):
    """Sous-catégorie d'article prêt-à-porter (ex. Robe → Robe de soirée).

    Chaque sous-catégorie appartient à une catégorie principale
    (`ReadyToWearItem.Category`) et à un tenant.
    """

    category = models.CharField(
        "catégorie principale",
        max_length=20,
        choices=[
            ("boubou", "Boubou"),
            ("robe", "Robe"),
            ("chemise", "Chemise"),
            ("pantalon", "Pantalon"),
            ("ensemble", "Ensemble"),
            ("accessoire", "Accessoire"),
            ("autre", "Autre"),
        ],
        db_index=True,
    )
    name = models.CharField("nom", max_length=80)
    slug = models.SlugField("slug", max_length=100, blank=True, db_index=True)
    order = models.PositiveIntegerField("ordre", default=0)

    class Meta:
        verbose_name = "sous-catégorie"
        verbose_name_plural = "sous-catégories"
        ordering = ["category", "order", "name"]
        unique_together = [("tenant", "category", "slug")]
        indexes = [
            models.Index(fields=["tenant", "category"]),
        ]

    def __str__(self) -> str:
        return f"{self.get_category_display()} — {self.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify

            base = slugify(self.name)[:100] or "sous-categorie"
            slug = base
            counter = 1
            while Subcategory.all_objects.filter(
                tenant=self.tenant, category=self.category, slug=slug
            ).exclude(pk=self.pk).exists():
                counter += 1
                slug = f"{base}-{counter}"
            self.slug = slug
        super().save(*args, **kwargs)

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
    subcategory = models.ForeignKey(
        Subcategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="items",
        verbose_name="sous-catégorie",
    )
    brand = models.CharField(
        "marque",
        max_length=80,
        blank=True,
        help_text="Nom de la marque (optionnel — laisser vide si c'est votre propre création).",
    )
    promotional_price = models.DecimalField(
        "prix promotionnel (FCFA)",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Prix réduit. Laisser vide si pas de promotion en cours.",
    )
    meta_title = models.CharField(
        "titre SEO",
        max_length=60,
        blank=True,
        help_text="Titre affiché dans Google (60 caractères max). Vide = nom du produit.",
    )
    meta_description = models.CharField(
        "description SEO",
        max_length=160,
        blank=True,
        help_text="Description affichée dans Google (160 caractères max).",
    )
    views_count = models.PositiveIntegerField(
        "nombre de vues",
        default=0,
        db_index=True,
        editable=False,
        help_text="Incrémenté automatiquement à chaque visite de la fiche publique.",
    )
    is_new_until = models.DateField(
        "nouveau jusqu'au",
        null=True,
        blank=True,
        help_text="Badge « Nouveau » actif jusqu'à cette date. Vide = détection auto (7 jours).",
    )
    has_sizes = models.BooleanField(
        "proposer des tailles",
        default=False,
        help_text="Activer pour proposer des tailles (XS, S, M, L, XL…).",
    )
    has_colors = models.BooleanField(
        "proposer des couleurs",
        default=False,
        help_text="Activer pour proposer des couleurs (rouge, bleu…).",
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
        """Vrai si le produit est nouveau.

        Priorité :
          1. Si `is_new_until` est défini et >= aujourd'hui → vrai.
          2. Sinon, fallback sur la détection auto (< 7 jours depuis création).
        """
        today = timezone.localdate()
        if self.is_new_until:
            return self.is_new_until >= today
        if not self.created_at:
            return False
        delta = timezone.now() - self.created_at
        return delta.days < 7

    @property
    def effective_price(self):
        """Prix affiché : promo si définie, sinon prix normal."""
        return self.promotional_price if self.is_on_promotion else self.price

    @property
    def is_on_promotion(self) -> bool:
        """Vrai si un prix promotionnel valide est défini."""
        return (
            self.promotional_price is not None
            and self.promotional_price < self.price
        )

    @property
    def has_discount(self) -> bool:
        """Pourcentage de réduction (arrondi à l'entier)."""
        if not self.is_on_promotion or not self.price:
            return 0
        discount = (1 - (self.promotional_price / self.price)) * 100
        return round(discount)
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
    """Vente prêt-à-porter — en-tête.

    Regroupe N lignes (`ReadyToWearSaleLine`). Le total est calculé
    à partir des lignes non supprimées.
    """

    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Espèces"
        MOBILE_MONEY = "mobile_money", "Mobile Money"
        BANK = "bank", "Virement bancaire"
        OTHER = "other", "Autre"

    reference = models.CharField("référence", max_length=30, db_index=True)
    client = models.ForeignKey(
        "clients.Client",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ready_to_wear_sales",
        verbose_name="client",
        help_text="Optionnel : laisser vide pour une vente comptoir.",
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
    total_price = models.DecimalField(
        "montant total (FCFA)",
        max_digits=12,
        decimal_places=2,
        editable=False,
        default=Decimal("0"),
    )

    class Meta:
        verbose_name = "vente prêt-à-porter"
        verbose_name_plural = "ventes prêt-à-porter"
        ordering = ["-sale_date", "-id"]
        unique_together = [("tenant", "reference")]
        indexes = [
            models.Index(fields=["tenant", "sale_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.reference} — {self.client_display}"

    def recalculate_total(self) -> None:
        """Recalcule le total à partir des lignes (utilise all_objects
        pour fonctionner hors contexte tenant)."""
        from django.db.models import DecimalField, ExpressionWrapper, F, Sum

        total = (
            ReadyToWearSaleLine.all_objects.filter(sale=self, is_deleted=False)
            .aggregate(
                s=Sum(
                    ExpressionWrapper(
                        F("quantity") * F("unit_price"),
                        output_field=DecimalField(max_digits=12, decimal_places=2),
                    )
                )
            )["s"]
            or Decimal("0")
        )
        self.total_price = total
        self.save(update_fields=["total_price", "updated_at"])

    @property
    def items_count(self) -> int:
        """Nombre total d'unités vendues (somme des quantités)."""
        return sum(
            line.quantity
            for line in ReadyToWearSaleLine.all_objects.filter(
                sale=self, is_deleted=False
            )
        )

    def get_lines(self):
        """Retourne les lignes non supprimées, indépendamment du contexte tenant.

        `self.lines.all()` utilise TenantManager qui renvoie un ensemble vide
        hors middleware. `get_lines()` garantit l'accès aux données en toutes
        circonstances (templates, PDF, tâches de fond, tests).
        """
        return ReadyToWearSaleLine.all_objects.filter(
            sale=self, is_deleted=False
        ).order_by("id")

    @property
    def client_display(self) -> str:
        if self.client_id:
            return self.client.get_full_name()
        return "Vente comptoir"

    @property
    def items_count(self) -> int:
        """Nombre total d'unités vendues (somme des quantités)."""
        return sum(
            line.quantity for line in self.lines.filter(is_deleted=False)
        )

class ReadyToWearSaleLine(TenantAwareModel):
    """Ligne de vente prêt-à-porter.

    Une vente = N lignes. Chaque ligne porte un article, une quantité
    et un prix unitaire (modifiable pour négociation).
    """

    sale = models.ForeignKey(
        ReadyToWearSale,
        on_delete=models.CASCADE,
        related_name="lines",
        verbose_name="vente",
    )
    item = models.ForeignKey(
        ReadyToWearItem,
        on_delete=models.PROTECT,
        related_name="sale_lines",
        verbose_name="article",
    )
    quantity = models.PositiveIntegerField("quantité", default=1)
    unit_price = models.DecimalField(
        "prix unitaire (FCFA)",
        max_digits=12,
        decimal_places=2,
    )

    class Meta:
        verbose_name = "ligne de vente"
        verbose_name_plural = "lignes de vente"
        ordering = ["id"]

    def __str__(self) -> str:
        return f"{self.item.name} ×{self.quantity}"

    def save(self, *args, **kwargs):
        if self.sale_id and not self.tenant_id:
            self.tenant_id = self.sale.tenant_id
        super().save(*args, **kwargs)

    @property
    def line_total(self) -> Decimal:
        return self.quantity * self.unit_price

class Collection(TenantAwareModel):
    """Collection thématique (Nouveautés, Promotions, Été, Mariage…).

    Deux modes :
      - `auto_rule = NEW` / `PROMO` / `FEATURED` : produits calculés dynamiquement.
      - `auto_rule = NONE` : produits choisis manuellement via M2M.
    """

    class AutoRule(models.TextChoices):
        NONE = "none", "Manuelle (sélection libre)"
        NEW = "new", "Nouveautés (30 derniers jours)"
        PROMO = "promo", "En promotion"
        FEATURED = "featured", "À la une"

    name = models.CharField("nom", max_length=100)
    slug = models.SlugField("slug", max_length=120, blank=True, db_index=True)
    description = models.TextField("description", blank=True)
    cover_image = models.ImageField(
        "image de couverture",
        upload_to="catalog/collections/",
        blank=True,
        null=True,
    )
    auto_rule = models.CharField(
        "règle automatique",
        max_length=20,
        choices=AutoRule.choices,
        default=AutoRule.NONE,
    )
    products = models.ManyToManyField(
        ReadyToWearItem,
        blank=True,
        related_name="collections",
        verbose_name="produits (si manuelle)",
    )
    order = models.PositiveIntegerField("ordre d'affichage", default=0)
    is_active = models.BooleanField("active", default=True, db_index=True)

    class Meta:
        verbose_name = "collection"
        verbose_name_plural = "collections"
        ordering = ["order", "name"]
        unique_together = [("tenant", "slug")]
        indexes = [
            models.Index(fields=["tenant", "is_active", "order"]),
        ]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify

            base = slugify(self.name)[:120] or "collection"
            slug = base
            counter = 1
            while Collection.all_objects.filter(
                tenant=self.tenant, slug=slug
            ).exclude(pk=self.pk).exists():
                counter += 1
                slug = f"{base}-{counter}"
            self.slug = slug
        super().save(*args, **kwargs)

    def get_products(self):
        """Retourne les produits de la collection selon la règle."""
        from datetime import timedelta

        from django.db.models import F, Q
        from django.utils import timezone

        today = timezone.localdate()
        base = ReadyToWearItem.all_objects.filter(
            tenant=self.tenant, is_active=True, is_deleted=False
        )

        if self.auto_rule == self.AutoRule.NEW:
            return base.filter(
                Q(is_new_until__gte=today)
                | Q(created_at__date__gte=today - timedelta(days=30))
            ).order_by("-created_at")

        if self.auto_rule == self.AutoRule.PROMO:
            return base.filter(
                promotional_price__isnull=False,
                promotional_price__lt=F("price"),
            ).order_by("-created_at")

        if self.auto_rule == self.AutoRule.FEATURED:
            return base.filter(is_featured=True).order_by("-created_at")

        # Manuelle : produits M2M
        # On passe par all_objects car self.products (related manager) utilise
        # TenantManager qui renvoie qs.none() hors contexte tenant (tests, tâches).
        return ReadyToWearItem.all_objects.filter(
            collections=self, is_active=True, is_deleted=False
        ).order_by("-created_at")

    @property
    def products_count(self) -> int:
        return self.get_products().count()