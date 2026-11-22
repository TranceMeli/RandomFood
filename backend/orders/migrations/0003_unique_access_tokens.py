import secrets

from django.db import migrations


def regenerate(apps, schema_editor):
    """AddField mit Callable setzt für Altzeilen denselben Wert; hier bekommt jede Bestellung einen eigenen."""
    Order = apps.get_model("orders", "Order")
    for order in Order.objects.all():
        order.access_token = secrets.token_urlsafe(24)
        order.save(update_fields=["access_token"])


class Migration(migrations.Migration):
    dependencies = [("orders", "0002_order_access_token_order_scheduled_for_order_tip_and_more")]
    operations = [migrations.RunPython(regenerate, migrations.RunPython.noop)]
