from django.db import migrations


def backfill(apps, schema_editor):
    """Bestehende Optionen kommen in eine optionale Gruppe „Extras“ (max. 3), damit nichts verloren geht."""
    OptionGroup = apps.get_model("catalog", "OptionGroup")
    ProductOption = apps.get_model("catalog", "ProductOption")
    # order_by() ist nötig: Die Standard-Sortierung des Modells würde distinct() sonst aushebeln.
    item_ids = ProductOption.objects.filter(group__isnull=True).order_by().values_list("menu_item_id", flat=True).distinct()
    for item_id in item_ids:
        group = OptionGroup.objects.create(menu_item_id=item_id, name="Extras", min_select=0, max_select=3, sort_order=1)
        ProductOption.objects.filter(menu_item_id=item_id, group__isnull=True).update(group=group)


class Migration(migrations.Migration):
    dependencies = [("catalog", "0003_alter_productoption_options_productoption_is_default_and_more")]
    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
