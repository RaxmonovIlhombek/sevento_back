"""Aktsiverka ma'lumotlarni o'qish uchun selectors.

Barcha hisob-kitoblar backendda, faqat o'qida (read-only) amalga oshiriladi.
Mavjud modellar (payments, sales, branches, catalog, accounts) dan foydalaniladi.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Optional

from django.db.models import Q, Sum, DecimalField, Value, CharField
from django.db.models.functions import Coalesce

from apps.branches import selectors as branch_selectors
from apps.payments.models import Customer, Payment, CustomerLedgerEntry, Debt
from apps.sales.models import Sale, SaleReturn
from apps.currency import selectors as currency_selectors


@dataclass(frozen=True)
class CustomerCard:
    id: int
    name: str
    phone: str
    address: str
    tin: str
    primary_branch_id: Optional[int]


    primary_branch_name: Optional[str]
    is_active: bool
    total_sales: Decimal
    total_payments: Decimal
    total_returns: Decimal
    outstanding_debt: Decimal
    debt_base: Decimal

def customer_card(customer: Customer, branch_id: Optional[int] = None) -> CustomerCard:
    """Mijoz kartochkasi: umumiy ko'rsatkiclar.

    Hisoblash barcha filiallar bo'yicha (bo'sh branch_id) yoki bitta filial bo'yicha.
    """
    qs_customer = Q(customer=customer)
    if branch_id is not None:
        qs_customer &= Q(branch_id=branch_id)

    # Sotuvlar (yakunlangan, bekor qilingan emas)
    sales_qs = Sale.objects.filter(qs_customer, status=Sale.Status.COMPLETED)
    total_sales = sales_qs.aggregate(
        s=Coalesce(Sum("total"), Decimal(0), output_field=DecimalField())
    )["s"]

    # To'lovlar (bajarilgan, mijozga tegishli)
    payments_qs = Payment.objects.filter(qs_customer, status=Payment.Status.COMPLETED)
    total_payments = payments_qs.aggregate(
        s=Coalesce(Sum("amount_base"), Decimal(0), output_field=DecimalField())
    )["s"]

    # Qaytarishlar
    returns_qs = SaleReturn.objects.filter(qs_customer)
    total_returns = returns_qs.aggregate(
        s=Coalesce(Sum("total_base"), Decimal(0), output_field=DecimalField())
    )["s"]

    # Qarz (Debt): remaining = amount - paid - returned
    open_debts = Debt.objects.filter(qs_customer, status=Debt.Status.OPEN)
    outstanding_debt = open_debts.aggregate(
        s=Coalesce(Sum("amount"), Decimal(0), output_field=DecimalField())
        - Coalesce(Sum("paid_amount"), Decimal(0), output_field=DecimalField())
        - Coalesce(Sum("returned_amount"), Decimal(0), output_field=DecimalField()),
    )["s"] or Decimal(0)

    base_currency_code = currency_selectors.base_currency_code()
    debt_base = outstanding_debt  # oddiq: shu valyutada

    return CustomerCard(
        id=customer.pk,
        name=customer.name,
        phone=customer.phone or "",
        address=customer.address or "",
        tin=customer.tin or "",
        primary_branch_id=customer.primary_branch_id,
        primary_branch_name=customer.primary_branch.name if customer.primary_branch else None,
        is_active=customer.is_active,
        total_sales=total_sales,
        total_payments=total_payments,
        total_returns=total_returns,
        outstanding_debt=outstanding_debt,
        debt_base=debt_base,
    )


def _opening_balance(customer: Customer, branch_id: Optional[int], date_from: date) -> Decimal:
    """Davr boshidagi qoldiq: date_from dan oldin barcha operatsiyalarning yig'indisi."""
    qs_customer = Q(customer=customer)
    if branch_id is not None:
        qs_customer &= Q(branch_id=branch_id)

    sales_before = Sale.objects.filter(
        qs_customer, status=Sale.Status.COMPLETED, completed_at__date__lt=date_from
    ).aggregate(s=Coalesce(Sum("total_base"), Decimal(0), output_field=DecimalField()))["s"]

    payments_before = Payment.objects.filter(
        qs_customer, status=Payment.Status.COMPLETED, received_at__date__lt=date_from
    ).aggregate(s=Coalesce(Sum("amount_base"), Decimal(0), output_field=DecimalField()))["s"]

    returns_before = SaleReturn.objects.filter(
        qs_customer, created_at__date__lt=date_from
    ).aggregate(s=Coalesce(Sum("total_base"), Decimal(0), output_field=DecimalField()))["s"]

    return sales_before - payments_before - returns_before


def customer_statement(
    customer: Customer,
    branch_id: Optional[int],
    date_from: date,
    date_to: date,
) -> StatementTotals:
    """Davr uchun hisob-kitoblar.

    Formulasi: yakuniy_qoldiq = boshlang'ich_qoldiq + olgan - to'langan - qaytarilgan
    """
    opening = _opening_balance(customer, branch_id, date_from)

    qs_customer = Q(customer=customer)
    if branch_id is not None:
        qs_customer &= Q(branch_id=branch_id)

    date_range = Q(completed_at__date__gte=date_from) & Q(completed_at__date__lte=date_to)

    total_sales = Sale.objects.filter(
        qs_customer, date_range, status=Sale.Status.COMPLETED
    ).aggregate(s=Coalesce(Sum("total_base"), Decimal(0), output_field=DecimalField()))["s"]

    total_payments = Payment.objects.filter(
        qs_customer, status=Payment.Status.COMPLETED,
        received_at__date__gte=date_from,
        received_at__date__lte=date_to,
    ).aggregate(s=Coalesce(Sum("amount_base"), Decimal(0), output_field=DecimalField()))["s"]

    total_returns = SaleReturn.objects.filter(
        qs_customer, created_at__date__gte=date_from, created_at__date__lte=date_to
    ).aggregate(s=Coalesce(Sum("total_base"), Decimal(0), output_field=DecimalField()))["s"]

    closing = opening + total_sales - total_payments - total_returns

    open_debts = Debt.objects.filter(qs_customer, status=Debt.Status.OPEN)
    total_debt = open_debts.aggregate(
        s=Coalesce(Sum("amount"), Decimal(0), output_field=DecimalField())
        - Coalesce(Sum("paid_amount"), Decimal(0), output_field=DecimalField())
        - Coalesce(Sum("returned_amount"), Decimal(0), output_field=DecimalField()),
    )["s"] or Decimal(0)

    return StatementTotals(
        opening_balance=opening,
        total_sales=total_sales,
        total_payments=total_payments,
        total_returns=total_returns,
        closing_balance=closing,
        total_debt=total_debt,
    )


@dataclass(frozen=True)
class StatementTotals:
    opening_balance: Decimal
    total_sales: Decimal
    total_payments: Decimal
    total_returns: Decimal
    closing_balance: Decimal
    total_debt: Decimal


@dataclass(frozen=True)
class OperationRow:
    id: int
    date: date
    type: str
    number: str
    info: str
    branch_id: int
    branch_name: str
    currency_code: str
    debit: Decimal
    credit: Decimal
    balance_after: Decimal
    document_type: str
    document_id: Optional[int]


def customers_queryset():
    return Customer.objects.filter(is_active=True).order_by("name", "id")



def customer_operations(
    customer: Customer,
    branch_id: Optional[int],
    date_from: date,
    date_to: date,
) -> list[OperationRow]:
    rows: list[OperationRow] = []

    qs_customer = Q(customer=customer)
    if branch_id is not None:
        qs_customer &= Q(branch_id=branch_id)

    sales = (
        Sale.objects.select_related("branch", "currency", "seller")
        .filter(qs_customer, status=Sale.Status.COMPLETED)
        .filter(completed_at__date__gte=date_from, completed_at__date__lte=date_to)
        .order_by("completed_at", "id")
    )
    for s in sales:
        rows.append(
            OperationRow(
                id=s.pk,
                date=s.completed_at.date(),
                type="SALE",
                number=s.number,
                info=f"{s.items.count()} tovar · {s.seller.full_name if s.seller else ''}",
                branch_id=s.branch_id,
                branch_name=s.branch.name,
                currency_code=s.currency.code,
                debit=s.total_base,
                credit=Decimal(0),
                balance_after=Decimal(0),
                document_type="sale",
                document_id=s.pk,
            )
        )

    payments = (
        Payment.objects.select_related("branch", "currency", "received_by", "method")
        .filter(qs_customer, status=Payment.Status.COMPLETED)
        .filter(received_at__date__gte=date_from, received_at__date__lte=date_to)
        .order_by("received_at", "id")
    )
    for p in payments:
        rows.append(
            OperationRow(
                id=p.pk,
                date=p.received_at.date(),
                type="PAYMENT",
                number=p.number,
                info=f"{p.method.name if p.method else ''} · {p.note or ''}".strip(" ·"),
                branch_id=p.branch_id,
                branch_name=p.branch.name,
                currency_code=p.currency.code,
                debit=Decimal(0),
                credit=p.amount_base,
                balance_after=Decimal(0),
                document_type="payment",
                document_id=p.pk,
            )
        )

    returns = (
        SaleReturn.objects.select_related("branch", "currency", "created_by")
        .filter(qs_customer)
        .filter(created_at__date__gte=date_from, created_at__date__lte=date_to)
        .order_by("created_at", "id")
    )
    for r in returns:
        rows.append(
            OperationRow(
                id=r.pk,
                date=r.created_at.date(),
                type="RETURN",
                number=r.number,
                info=f"Qaytarish: {r.reason or ''} · {r.created_by.full_name if r.created_by else ''}",
                branch_id=r.branch_id,
                branch_name=r.branch.name,
                currency_code=r.currency.code,
                debit=Decimal(0),
                credit=r.total_base,
                balance_after=Decimal(0),
                document_type="sale_return",
                document_id=r.pk,
            )
        )

    rows.sort(key=lambda r: (r.date, r.type, r.id))

    balance = _opening_balance(customer, branch_id, date_from)
    result: list[OperationRow] = []
    for row in rows:
        balance = balance + row.debit - row.credit
        result.append(
            OperationRow(
                id=row.id,
                date=row.date,
                type=row.type,
                number=row.number,
                info=row.info,
                branch_id=row.branch_id,
                branch_name=row.branch_name,
                currency_code=row.currency_code,
                debit=row.debit,
                credit=row.credit,
                balance_after=balance,
                document_type=row.document_type,
                document_id=row.document_id,
            )
        )
    return result


def branches_queryset():
    return branch_selectors.active_branches()
