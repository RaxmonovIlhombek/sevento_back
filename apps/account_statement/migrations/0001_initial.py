"""Aktsiverka: ilk migration."""

from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("payments", "__latest__"),
        ("branches", "__latest__"),
        ("currency", "__latest__"),
        ("accounts", "__latest__"),
    ]

    operations = [
        migrations.CreateModel(
            name="OperationNumber",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("prefix", models.CharField(max_length=10, db_index=True)),
                ("year", models.PositiveSmallIntegerField(db_index=True)),
                ("last_number", models.PositiveIntegerField(default=0)),
            ],
            options={
                "verbose_name": "Operatsiya raqami ketma-ketligi",
                "verbose_name_plural": "Operatsiya raqamlari ketma-ketligi",
                "ordering": ["prefix", "year"],
                "unique_together": {("prefix", "year")},
            },
        ),
        migrations.CreateModel(
            name="CustomerStatement",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("date_from", models.DateField()),
                ("date_to", models.DateField()),
                ("opening_balance", models.DecimalField(decimal_places=4, default=0, max_digits=20)),
                ("total_sales", models.DecimalField(decimal_places=4, default=0, max_digits=20)),
                ("total_payments", models.DecimalField(decimal_places=4, default=0, max_digits=20)),
                ("total_returns", models.DecimalField(decimal_places=4, default=0, max_digits=20)),
                ("closing_balance", models.DecimalField(decimal_places=4, default=0, max_digits=20)),
                ("total_debt", models.DecimalField(decimal_places=4, default=0, max_digits=20)),
                (
                    "branch",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="account_statements",
                        to="branches.branch",
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="accounts.user",
                    ),
                ),
                (
                    "currency",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="currency.currency",
                    ),
                ),
                (
                    "customer",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="account_statements",
                        to="payments.customer",
                    ),
                ),
            ],
            options={
                "verbose_name": "Aktsiverka hisoboti",
                "verbose_name_plural": "Aktsiverka hisobotlari",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="customerstatement",
            index=models.Index(
                fields=["customer", "branch", "-date_to"],
                name="account_stat_customer_branch_date_to_idx",
            ),
        ),
    ]
