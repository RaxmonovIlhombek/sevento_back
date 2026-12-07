from django.apps import AppConfig


class SecurityConfig(AppConfig):
    name = "apps.security"
    label = "security"
    verbose_name = "Xavfsizlik (2FA, kirish tarixi)"

    def ready(self) -> None:
        from . import subscribers  # noqa: F401
