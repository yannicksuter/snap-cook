# SPDX-License-Identifier: AGPL-3.0-or-later
"""A recipe's source link as long as an import takes it: up to 2000 characters.

Django's default of 200 refused a link with an ad's tracking on it, and saving
that draft failed. Widening a column keeps every row as it is.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0002_recipe_search_terms"),
    ]

    operations = [
        migrations.AlterField(
            model_name="recipe",
            name="source_url",
            field=models.URLField(blank=True, default="", max_length=2000),
        ),
    ]
