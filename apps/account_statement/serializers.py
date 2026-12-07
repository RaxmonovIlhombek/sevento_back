"""Aktsiverka serializatorlar.

Dataclasslar (selectors.dagi CustomerCard, StatementTotals, OperationRow)
va Sale/SaleItem/SaleReturn modellarini JSON ga aylantiradi.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from rest_framework import serializers

from apps.payments.models import Customer
from apps.sales.models import Sale, SaleItem, SaleReturn, SaleReturnItem
from apps.branches.models import Branch
from apps.catalog.models import Product


class CustomerCardSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    phone = serializers.CharField()
    address = serializers.CharField()
    tin = serializers.CharField()
    primary_branch_id = serializers.IntegerField(allow_null=True)
    primary_branch_name = serializers.CharField(allow_null=True)
    is_active = serializers.BooleanField()
    total_sales = serializers.DecimalField(max_digits=20, decimal_places=4)
    total_payments = serializers.DecimalField(max_digits=20, decimal_places=4)
    total_returns = serializers.DecimalField(max_digits=20, decimal_places=4)
    outstanding_debt = serializers.DecimalField(max_digits=20, decimal_places=4)
    debt_base = serializers.DecimalField(max_digits=20, decimal_places=4)


class StatementSerializer(serializers.Serializer):
    opening_balance = serializers.DecimalField(max_digits=20, decimal_places=4)
    total_sales = serializers.DecimalField(max_digits=20, decimal_places=4)
    total_payments = serializers.DecimalField(max_digits=20, decimal_places=4)
    total_returns = serializers.DecimalField(max_digits=20, decimal_places=4)
    closing_balance = serializers.DecimalField(max_digits=20, decimal_places=4)
    total_debt = serializers.DecimalField(max_digits=20, decimal_places=4)


class OperationSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    date = serializers.DateField()
    type = serializers.CharField()
    number = serializers.CharField()
    info = serializers.CharField()
    branch_id = serializers.IntegerField()
    branch_name = serializers.CharField()
    currency_code = serializers.CharField()
    debit = serializers.DecimalField(max_digits=20, decimal_places=4)
    credit = serializers.DecimalField(max_digits=20, decimal_places=4)
    balance_after = serializers.DecimalField(max_digits=20, decimal_places=4)
    document_type = serializers.CharField()
    document_id = serializers.IntegerField(allow_null=True)


class SaleItemInvoiceSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    unit_code = serializers.CharField(source="product.unit.code", read_only=True)

    class Meta:
        model = SaleItem
        fields = [
            "position",
            "product",
            "product_name",
            "product_sku",
            "unit_code",
            "quantity",
            "unit_price",
            "discount_amount",
            "line_total",
        ]
        read_only_fields = fields


class InvoiceSerializer(serializers.ModelSerializer):
    """Faktura (primesheniya) — Sale va SaleItem asosida."""

    branch_name = serializers.CharField(source="branch.name", read_only=True)
    seller_name = serializers.CharField(source="seller.full_name", read_only=True)
    customer_name = serializers.CharField(
        source="customer.name", read_only=True, default=None, allow_null=True
    )
    currency_code = serializers.CharField(source="currency.code", read_only=True)
    items = SaleItemInvoiceSerializer(many=True, read_only=True)

    class Meta:
        model = Sale
        fields = [
            "number",
            "status",
            "branch",
            "branch_name",
            "seller",
            "seller_name",
            "customer",
            "customer_name",
            "currency",
            "currency_code",
            "subtotal",
            "discount_total",
            "total",
            "total_base",
            "paid_total",
            "debt_amount",
            "returned_total",
            "due_date",
            "completed_at",
            "note",
            "items",
        ]
        read_only_fields = fields


class CustomerStatementListSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    phone = serializers.CharField()
    primary_branch_name = serializers.CharField(allow_null=True)
    outstanding_debt = serializers.DecimalField(max_digits=20, decimal_places=4)
    debt_base = serializers.DecimalField(max_digits=20, decimal_places=4)
