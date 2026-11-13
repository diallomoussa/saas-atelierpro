"""Services de l'app production."""

from __future__ import annotations

from apps.orders.models import Order
from apps.production.models import ProductionProgress, ProductionStage


DEFAULT_STAGES = [
    {"name": "Découpe", "order": 1},
    {"name": "Assemblage", "order": 2},
    {"name": "Couture", "order": 3},
    {"name": "Finitions", "order": 4},
    {"name": "Contrôle qualité", "order": 5},
]


def ensure_default_stages(tenant) -> None:
    """Crée les étapes par défaut pour un tenant qui n'en a aucune.

    Idempotent : ne fait rien si le tenant possède déjà au moins une étape.
    """
    if ProductionStage.all_objects.filter(tenant=tenant).exists():
        return
    for data in DEFAULT_STAGES:
        ProductionStage.all_objects.create(tenant=tenant, **data)


def ensure_progress_for_order(order: Order) -> None:
    """Crée les lignes de progression manquantes pour une commande.

    Pour chaque étape active du tenant, si la commande n'a pas de
    progression correspondante, on la crée. Idempotent.
    """
    active_stages = ProductionStage.all_objects.filter(
        tenant=order.tenant, is_active=True, is_deleted=False
    ).order_by("order")
    for stage in active_stages:
        ProductionProgress.all_objects.get_or_create(
            tenant=order.tenant,
            order=order,
            stage=stage,
        )


def order_progress_summary(order: Order) -> dict:
    """Retourne un résumé d'avancement pour l'affichage."""
    qs = ProductionProgress.all_objects.filter(order=order, is_deleted=False)
    total = qs.count()
    done = qs.filter(status=ProductionProgress.Status.DONE).count()
    in_progress = qs.filter(status=ProductionProgress.Status.IN_PROGRESS).count()
    percent = int((done / total) * 100) if total else 0
    return {
        "total": total,
        "done": done,
        "in_progress": in_progress,
        "pending": total - done - in_progress,
        "percent": percent,
    }


def advance_and_sync_order(order: Order) -> None:
    """Synchronise le statut de la commande avec l'état de production.

    Règles :
      - Si au moins une étape est in_progress/done et que la commande est
        draft/confirmed → passe à in_production.
      - Si toutes les étapes sont done et que la commande est in_production
        → passe à completed.
    Ne modifie jamais les statuts terminaux (delivered, cancelled).
    """
    if order.status in {Order.Status.DELIVERED, Order.Status.CANCELLED}:
        return
    qs = ProductionProgress.all_objects.filter(order=order, is_deleted=False)
    if not qs.exists():
        return
    has_started = qs.exclude(status=ProductionProgress.Status.PENDING).exists()
    all_done = not qs.exclude(status=ProductionProgress.Status.DONE).exists()

    if all_done and order.status == Order.Status.IN_PRODUCTION:
        order.status = Order.Status.COMPLETED
        order.save(update_fields=["status", "updated_at"])
    elif has_started and order.status in {Order.Status.DRAFT, Order.Status.CONFIRMED}:
        order.status = Order.Status.IN_PRODUCTION
        order.save(update_fields=["status", "updated_at"])