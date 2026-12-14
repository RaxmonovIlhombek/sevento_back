"""Aktsiverka API viewlar.

Barcha hisob-kitoblar services orqali backendda hisoblanadi.
"""

from __future__ import annotations

from datetime import date

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.payments.models import Customer

from . import services
from .selectors import customers_queryset
from .serializers import (
    CustomerCardSerializer,
    CustomerStatementListSerializer,
    InvoiceSerializer,
    OperationSerializer,
    StatementSerializer,
)


def _parse_date(value, fallback: date) -> date:
    if not value:
        return fallback
    if isinstance(value, date):
        return value
    try:
        return timezone.datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return fallback


class CustomerCardViewSet(viewsets.ViewSet):
    """Mijozlar ro'yxati va mijoz kartochkasi."""

    serializer_class = CustomerStatementListSerializer
    lookup_value_regex = r"\d+"

    permission_classes = [IsAuthenticated]

    def list(self, request):
        branch_id = request.query_params.get("branch")
        branch_id = int(branch_id) if branch_id and branch_id.isdigit() else None

        qs = customers_queryset()
        data = []
        for c in qs:
            card = services.get_customer_card(c, branch_id)
            data.append(
                CustomerStatementListSerializer(
                    {
                        "id": card.id,
                        "name": card.name,
                        "phone": card.phone,
                        "primary_branch_name": card.primary_branch_name,
                        "outstanding_debt": card.outstanding_debt,
                        "debt_base": card.debt_base,
                    }
                ).data
            )
        return Response(data)

    @extend_schema(responses=CustomerCardSerializer)
    @action(detail=True, methods=["get"], url_path="card")
    def card(self, request, pk=None):
        """Mijoz kartochkasi (ism, telefon, manzil, filial, balanslar)."""
        branch_id = request.query_params.get("branch")
        branch_id = int(branch_id) if branch_id and branch_id.isdigit() else None

        customer = Customer.objects.filter(pk=pk).first()
        if not customer:
            return Response({"detail": "Mijoz topilmadi"}, status=status.HTTP_404_NOT_FOUND)

        card = services.get_customer_card(customer, branch_id)
        return Response(CustomerCardSerializer(card).data)


class StatementViewSet(viewsets.ViewSet):
    serializer_class = StatementSerializer
    """Aktsiverka hisoboti va operatsiyalar jadvali."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses=StatementSerializer)
    def list(self, request):
        """Hisob-kitob yig'indisi (StatementTotals)."""
        customer_id = request.query_params.get("customer")
        branch_id = request.query_params.get("branch")
        date_from = _parse_date(
            request.query_params.get("date_from"), timezone.localdate().replace(day=1)
        )
        date_to = _parse_date(request.query_params.get("date_to"), timezone.localdate())

        branch_id = int(branch_id) if branch_id and branch_id.isdigit() else None

        if not customer_id:
            return Response(
                {"detail": "customer parametri majburiy"}, status=status.HTTP_400_BAD_REQUEST
            )

        customer = Customer.objects.filter(pk=customer_id).first()
        if not customer:
            return Response({"detail": "Mijoz topilmadi"}, status=status.HTTP_404_NOT_FOUND)

        totals = services.compute_statement(customer, branch_id, date_from, date_to)
        return Response(StatementSerializer(totals).data)

    @extend_schema(responses=OperationSerializer(many=True))
    @action(detail=False, methods=["get"], url_path="operations")
    def operations(self, request):
        """Barcha operatsiyalar xronologik jadvali."""
        customer_id = request.query_params.get("customer")
        branch_id = request.query_params.get("branch")
        date_from = _parse_date(
            request.query_params.get("date_from"), timezone.localdate().replace(day=1)
        )
        date_to = _parse_date(request.query_params.get("date_to"), timezone.localdate())

        branch_id = int(branch_id) if branch_id and branch_id.isdigit() else None

        if not customer_id:
            return Response(
                {"detail": "customer parametri majburiy"}, status=status.HTTP_400_BAD_REQUEST
            )

        customer = Customer.objects.filter(pk=customer_id).first()
        if not customer:
            return Response({"detail": "Mijoz topilmadi"}, status=status.HTTP_404_NOT_FOUND)

        rows = services.get_customer_operations(customer, branch_id, date_from, date_to)
        return Response(OperationSerializer(rows, many=True).data)


class InvoiceViewSet(viewsets.ViewSet):
    """Faktura (primesheniya) tafsiloti."""

    serializer_class = InvoiceSerializer
    lookup_value_regex = r"\d+"

    permission_classes = [IsAuthenticated]

    def retrieve(self, request, pk=None):
        """Savdo fakturasi (Sale va itemlar). JSON yoki PDF (?format=pdf)."""
        from apps.sales.models import Sale

        sale = Sale.objects.filter(pk=pk).first()
        if not sale:
            return Response({"detail": "Savdo topilmadi"}, status=status.HTTP_404_NOT_FOUND)

        if request.query_params.get("format") == "pdf":
            return self._invoice_pdf(sale)

        return Response(InvoiceSerializer(sale).data)

    def _invoice_pdf(self, sale):
        """HTML → PDF faktura (WeasyPrint)."""
        try:
            from weasyprint import HTML
        except ImportError:
            return Response(
                {"detail": "PDF kutubxonasi o'rnatilmagan (weasyprint)."},
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        from django.http import HttpResponse
        from django.template.loader import render_to_string

        serializer = InvoiceSerializer(sale)
        html = render_to_string(
            "account_statement/invoice.html",
            {"sale": serializer.data, "base_url": self.request.build_absolute_uri("/")},
        )
        pdf_bytes = HTML(string=html, base_url=self.request.build_absolute_uri("/")).write_pdf()

        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="faktura-{sale.number}.pdf"'
        return response
