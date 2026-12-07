from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(
    "account-statement/customers", views.CustomerCardViewSet, basename="account-statement-customer"
)
router.register(
    "account-statement/statement", views.StatementViewSet, basename="account-statement"
)
router.register(
    "account-statement/invoices", views.InvoiceViewSet, basename="account-statement-invoice"
)

urlpatterns = router.urls
