from django.apps import AppConfig


class RealtimeConfig(AppConfig):
    name = "apps.realtime"
    label = "realtime"
    verbose_name = "Real vaqt"

    def ready(self) -> None:
        from . import subscribers  # noqa: F401
