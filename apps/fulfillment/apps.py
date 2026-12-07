from django.apps import AppConfig


class FulfillmentConfig(AppConfig):
    name = "apps.fulfillment"
    label = "fulfillment"
    verbose_name = "Yetkazish jarayoni"

    def ready(self) -> None:
        from . import subscribers  # noqa: F401
