"""Aktsiverka biznes-logika (services).

Barcha hisob-kitoblar backendda amalga oshiriladi. Frontend faqat natijalarni ko'rsatadi.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Optional

from django.db import transaction

from apps.payments.models import Customer
from .models import OperationNumber
from . import selectors


def get_customer_card(customer: Customer, branch_id: Optional[int] = None):
    """Mijoz kartochkasi ma'lumotlarini qaytaradi."""
    return selectors.customer_card(customer, branch_id)


def compute_statement(
    customer: Customer,
    branch_id: Optional[int],
    date_from: date,
    date_to: date,
):
    """Davr uchun aktsiverka hisob-kitobini hisoblaydi.

    Formulasi: yakuniy_qoldiq = boshlang'ich_qoldiq + olgan - to'langan - qaytarilgan
    """
    return selectors.customer_statement(customer, branch_id, date_from, date_to)


def get_customer_operations(
    customer: Customer,
    branch_id: Optional[int],
    date_from: date,
    date_to: date,
):
    """Barcha operatsiyalarning xronologik jadvalini qaytaradi."""
    return selectors.customer_operations(customer, branch_id, date_from, date_to)


def allocate_operation_number(prefix: str) -> str:
    """Avtomatik, unikal va ketma-ket operatsiya raqamini yaratadi (PR / PAY / RET)."""
    with transaction.atomic():
        return OperationNumber.next_number(prefix)
