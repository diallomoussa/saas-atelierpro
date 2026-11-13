"""Seed des formules tarifaires par défaut.

Données de référence essentielles : sans formule active, l'inscription
publique (`register_atelier`) échoue. Ces formules sont créées une fois,
puis gérées via le back-office SaaS (Étape 16).
"""

from decimal import Decimal

from django.db import migrations


DEFAULT_PLANS = [
    {
        "slug": "essentiel",
        "name": "Essentiel",
        "description": "Pour les petits ateliers (1 à 3 utilisateurs).",
        "price_monthly": Decimal("5000"),
        "price_yearly": Decimal("50000"),
        "max_users": 3,
        "max_orders_per_month": 100,
        "max_clients": 200,
        "features": {
            "production": False,
            "inventory": False,
            "reports_pdf": True,
            "reports_excel": False,
            "notifications": True,
        },
        "sort_order": 1,
    },
    {
        "slug": "pro",
        "name": "Pro",
        "description": "Pour les ateliers établis (4 à 10 utilisateurs).",
        "price_monthly": Decimal("15000"),
        "price_yearly": Decimal("150000"),
        "max_users": 10,
        "max_orders_per_month": None,
        "max_clients": None,
        "features": {
            "production": True,
            "inventory": True,
            "reports_pdf": True,
            "reports_excel": True,
            "notifications": True,
        },
        "sort_order": 2,
    },
    {
        "slug": "premium",
        "name": "Premium",
        "description": "Pour les ateliers multi-sites et chaînes.",
        "price_monthly": Decimal("30000"),
        "price_yearly": Decimal("300000"),
        "max_users": None,
        "max_orders_per_month": None,
        "max_clients": None,
        "features": {
            "production": True,
            "inventory": True,
            "reports_pdf": True,
            "reports_excel": True,
            "notifications": True,
            "multi_site": True,
        },
        "sort_order": 3,
    },
]


def seed_plans(apps, schema_editor):
    Plan = apps.get_model("tenants", "Plan")
    for data in DEFAULT_PLANS:
        slug = data["slug"]
        defaults = {k: v for k, v in data.items() if k != "slug"}
        Plan.objects.update_or_create(slug=slug, defaults=defaults)


def unseed_plans(apps, schema_editor):
    Plan = apps.get_model("tenants", "Plan")
    Plan.objects.filter(slug__in=[p["slug"] for p in DEFAULT_PLANS]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("tenants", "0002_plan_tenantsettings_subscription"),
    ]

    operations = [
        migrations.RunPython(seed_plans, unseed_plans),
    ]