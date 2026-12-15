"""Freno a intentos repetidos de contraseña (fuerza bruta).

Cuenta los intentos fallidos por IP y por usuario. Si se pasan del límite, se rechaza
cualquier intento (aunque la contraseña sea correcta) hasta que pase la ventana de tiempo.
Aplica al login del Cotizador y al del panel /admin, porque actúa en el backend.
"""

import hashlib

from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.signals import user_login_failed
from django.core.cache import cache
from django.dispatch import receiver

VENTANA = 15 * 60  # segundos
MAX_POR_IP = 5
MAX_POR_USUARIO = 10


def ip_cliente(request) -> str:
    """El contenedor solo es accesible a través del proxy de Tailscale, que agrega la IP real
    al final de X-Forwarded-For; por eso se toma el último valor."""
    if request is None:
        return "sin-request"
    reenviada = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if reenviada:
        return reenviada.split(",")[-1].strip()
    return request.META.get("REMOTE_ADDR", "desconocida")


def _claves(request, usuario) -> list[tuple[str, int]]:
    u = hashlib.sha256((usuario or "").lower().encode()).hexdigest()[:16]
    return [(f"login-ip:{ip_cliente(request)}", MAX_POR_IP), (f"login-usr:{u}", MAX_POR_USUARIO)]


def bloqueado(request, usuario) -> bool:
    return any(cache.get(clave, 0) >= maximo for clave, maximo in _claves(request, usuario))


def registrar_fallo(request, usuario) -> None:
    for clave, _ in _claves(request, usuario):
        if cache.add(clave, 1, VENTANA):
            continue
        try:
            cache.incr(clave)
        except ValueError:
            cache.set(clave, 1, VENTANA)


def limpiar(request, usuario) -> None:
    cache.delete_many([clave for clave, _ in _claves(request, usuario)])


class BackendConFreno(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None:
            username = kwargs.get(self._user_model_username_field(), "")
        if bloqueado(request, username):
            return None
        usuario = super().authenticate(request, username=username, password=password, **kwargs)
        if usuario is not None:
            limpiar(request, username)
        return usuario

    @staticmethod
    def _user_model_username_field():
        from django.contrib.auth import get_user_model

        return get_user_model().USERNAME_FIELD


@receiver(user_login_failed)
def _al_fallar(sender, credentials, request=None, **kwargs):
    registrar_fallo(request, credentials.get("username", ""))
