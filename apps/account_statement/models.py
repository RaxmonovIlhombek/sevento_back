"""Aktsiverka moduli modellar.

Mavjud ma'lumotlar bilan bog'lanish orqali ishlaydi:
- payments.Customer — mijoz
- payments.Payment — to'lov
- payments.Debt — nasiya qarzi
- payments.CustomerLedgerEntry — mijoz journali
- sales.Sale / SaleItem — sotuv va qatorlar
- sales.SaleReturn / SaleReturnItem — qaytarish
- branches.Branch — filial
- accounts.User — xodim

Ortiga alohida transaktsiya jadvali yaratilmaydi; barcha operatsiyalar yuqoridagi
modellardan birlashtirilgan (union) sifatida qaytariladi.
"""

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import TimeStampedModel


class OperationNumber(TimeStampedModel):
    """Avtomatik operatsiya raqami ketma-ketligi.

    Prefixlar: PR (sotuv/primesheniya), PAY (to'lov), RET (qaytarish).
    Raqamlar yil va prefix bo'yicha ketma-ket generatsiya qilinadi.
    Parallel operatsiyalarda takrorlanmasligi `select_for_update` lock bilan ta'minlanadi.
    """

    prefix = models.CharField(max_length=10, db_index=True)
    year = models.PositiveSmallIntegerField(db_index=True)
    last_number = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Operatsiya raqami ketma-ketligi"
        verbose_name_plural = "Operatsiya raqamlari ketma-ketligi"
        unique_together = [("prefix", "year")]
        ordering = ["prefix", "year"]

    def __str__(self) -> str:
        return f"{self.prefix}/{self.year}: {self.last_number}"

    @classmethod
    def next_number(cls, prefix: str) -> str:
        """Ketma-ket raqamni ayirib olish (parallel-xavfli)."""
        year = timezone.localdate().year
        with models.transaction.atomic():
            row = (
                cls.objects.select_for_update()
                .filter(prefix=prefix, year=year)
                .first()
            )
            if row is None:
                row = cls.objects.create(prefix=prefix, year=year, last_number=1)
                return f"{prefix}-{year}-{str(1).zfill(6)}"
            row.last_number += 1
            row.save(update_fields=["last_number", "updated_at"])
            return f"{prefix}-{year}-{str(row.last_number).zfill(6)}"


class CustomerStatement(TimeStampedModel):
    """Aktsiverka hisoboti nuqtasi (snapshot).

    Hisob-onlayn hisoblaydi, lekin arxivlash va eksport uchun nuqta saqlanishi mumkin.
    """

    customer = models.ForeignKey(
        "payments.Customer",
        on_delete=models.PROTECT,
        related_name="account_statements",
    )
    branch = models.ForeignKey(
        "branches.Branch",
        on_delete=models.PROTECT,
        related_name="account_statements",
        null=True,
        blank=True,
        help_text="Bo'sh — barcha filiallar",
    )
    date_from = models.DateField()
    date_to = models.DateField()
    currency = models.ForeignKey("currency.Currency", on_delete=models.PROTECT, related_name="+")

    opening_balance = models.DecimalField(max_digits=20, decimal_places=4, default=0)
    total_sales = models.DecimalField(max_digits=20, decimal_places=4, default=0)
    total_payments = models.DecimalField(max_digits=20, decimal_places=4, default=0)
    total_returns = models.DecimalField(max_digits=20, decimal_places=4, default=0)
    closing_balance = models.DecimalField(max_digits=20, decimal_places=4, default=0)
    total_debt = models.DecimalField(max_digits=20, decimal_places=4, default=0)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
    )

    class Meta:
        verbose_name = "Aktsiverka hisoboti"
        verbose_name_plural = "Aktsiverka hisobotlari"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["customer", "branch", "-date_to"]),
        ]

    def __str__(self) -> str:
        return f"{self.customer} {self.date_from} → {self.date_to}"
