from django.db import migrations, models
import uuid


def fill_tokens(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    for order in Order.objects.filter(public_token__isnull=True):
        order.public_token = uuid.uuid4()
        order.save(update_fields=["public_token"])


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0001_initial"),
    ]

    operations = [
        # 1. Ajoute la colonne NULLABLE (pas d'index unique, pas de collision)
        migrations.AddField(
            model_name="order",
            name="public_token",
            field=models.UUIDField(editable=False, null=True),
        ),
        # 2. Remplit chaque ligne avec un UUID distinct
        migrations.RunPython(fill_tokens, migrations.RunPython.noop),
        # 3. Verrouille : unique + non-null
        migrations.AlterField(
            model_name="order",
            name="public_token",
            field=models.UUIDField(
                default=uuid.uuid4,
                editable=False,
                unique=True,
                verbose_name="token public",
                help_text="Lien public de suivi client (sans authentification).",
            ),
        ),
    ]
