from django.contrib import admin

from .models import OperationNumber, CustomerStatement


@admin.register(OperationNumber)
class OperationNumberAdmin(admin.ModelAdmin):
    list_display = ["prefix", "year", "last_number"]
    list_filter = ["prefix", "year"]
    search_fields = ["prefix"]


@admin.register(CustomerStatement)
class CustomerStatementAdmin(admin.ModelAdmin):
    list_display = ["customer", "branch", "date_from", "date_to", "closing_balance", "created_at"]
    list_filter = ["branch", "created_at"]
    search_fields = ["customer__name"]
