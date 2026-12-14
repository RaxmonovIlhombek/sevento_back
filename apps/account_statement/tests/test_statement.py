"""Aktsiverka hisoblash va raqam generatsiyasi testlari."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.account_statement import services
from apps.account_statement.models import OperationNumber
from apps.accounts.models import Role, User
from apps.branches.models import Branch
from apps.catalog.models import PriceType, Product, Unit
from apps.currency.models import Currency
from apps.payments.models import Customer, Payment, PaymentMethod
from apps.sales.models import Sale, SaleItem


@pytest.fixture
def branch(db):
    return Branch.objects.create(code="T1", name="Toshkent-1", type="shop")


@pytest.fixture
def currency(db):
    return Currency.objects.get(code="UZS")


@pytest.fixture
def price_type(db):
    return PriceType.objects.create(code="statement-test", name="Test", is_default=False)


@pytest.fixture
def customer(db, branch):
    return Customer.objects.create(
        name="Test Mijoz",
        phone="+998901234567",
        primary_branch=branch,
    )


@pytest.fixture
def user(db, branch):
    role = Role.objects.create(code="test_role", name="Test")
    return User.objects.create_user(
        username="testuser", full_name="Test User", role=role, password="pass"
    )


@pytest.fixture
def product(db, branch):
    unit, _ = Unit.objects.get_or_create(
        code="dona", defaults={"name": "Dona", "decimal_places": 0}
    )
    return Product.objects.create(sku="P-001", name="Test Tovar", unit=unit)


def test_operation_number_unique_and_sequential(db):
    """Raqamlar takrorlanmasligi va ketma-ketligi."""
    n1 = OperationNumber.next_number("PR")
    n2 = OperationNumber.next_number("PR")
    n3 = OperationNumber.next_number("PAY")
    assert n1.endswith("-000001")
    assert n2.endswith("-000002")
    assert n3.endswith("-000001")
    assert n1 != n2 != n3


def test_compute_statement_formula(db, customer, branch, currency, product, price_type, user):
    """Yakuniy qoldiq = boshlang'ich + olgan - to'langan - qaytarilgan."""
    today = timezone.localdate()
    from_dt = today - timedelta(days=2)
    to_dt = today

    sale = Sale.objects.create(
        number="S-TEST-1",
        branch=branch,
        seller=user,
        price_type=price_type,
        customer=customer,
        status=Sale.Status.COMPLETED,
        currency=currency,
        rate_to_base=1,
        subtotal=Decimal("100000"),
        discount_total=Decimal("0"),
        total=Decimal("100000"),
        total_base=Decimal("100000"),
        cost_base=Decimal("50000"),
        paid_total=Decimal("0"),
        debt_amount=Decimal("100000"),
        completed_at=timezone.now(),
    )
    SaleItem.objects.create(
        sale=sale,
        product=product,
        position=1,
        quantity=Decimal("10"),
        unit_price=Decimal("10000"),
        discount_amount=Decimal("0"),
        line_total=Decimal("100000"),
        cost_base=Decimal("50000"),
    )

    method, _ = PaymentMethod.objects.get_or_create(
        code="cash", defaults={"name": "Naqd", "is_cash": True}
    )
    Payment.objects.create(
        number="PAY-TEST-1",
        branch=branch,
        method=method,
        customer=customer,
        kind="payment",
        direction="in",
        currency=currency,
        rate_to_base=1,
        amount=Decimal("40000"),
        amount_base=Decimal("40000"),
        status=Payment.Status.COMPLETED,
        document_type="sale",
        document_id=sale.pk,
        received_by=user,
        received_at=timezone.now(),
    )

    totals = services.compute_statement(customer, branch.id, from_dt, to_dt)
    assert totals.opening_balance == Decimal("0")
    assert totals.total_sales == Decimal("100000")
    assert totals.total_payments == Decimal("40000")
    assert totals.total_returns == Decimal("0")
    assert totals.closing_balance == Decimal("60000")

    operations = services.get_customer_operations(customer, branch.id, from_dt, to_dt)
    assert [operation.type for operation in operations] == ["PAYMENT", "SALE"]
    assert operations[0].balance_after == Decimal("-40000")
    assert operations[1].balance_after == Decimal("60000")
