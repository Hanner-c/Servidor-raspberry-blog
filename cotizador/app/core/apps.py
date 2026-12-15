from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "core"
    verbose_name = "Cotizador"

    def ready(self):
        from . import seguridad  # noqa: F401 - registra la señal de login fallido
