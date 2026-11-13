"""Commande : génère les notifications pour tous les tenants."""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.notifications.services import generate_notifications
from apps.tenants.models import Tenant


class Command(BaseCommand):
    help = "Génère les notifications internes pour tous les ateliers actifs."

    def add_arguments(self, parser):
        parser.add_argument(
            "--tenant",
            type=str,
            help="Limiter à un slug de tenant spécifique.",
        )

    def handle(self, *args, **options):
        qs = Tenant.objects.exclude(status=Tenant.Status.CANCELLED)
        if options.get("tenant"):
            qs = qs.filter(slug=options["tenant"])

        total_created = 0
        for tenant in qs:
            result = generate_notifications(tenant)
            total_created += result["created"]
            self.stdout.write(
                f"[{tenant.slug}] {result['created']} notification(s) créée(s) — {result['by_type']}"
            )

        self.stdout.write(self.style.SUCCESS(f"Total : {total_created} notification(s)."))