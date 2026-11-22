import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("catalog", "0004_backfill_option_groups")]
    operations = [
        migrations.AlterField(
            model_name="productoption",
            name="group",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="options", to="catalog.optiongroup"),
        )
    ]
