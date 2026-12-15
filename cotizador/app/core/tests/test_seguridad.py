import pytest
from django.core.cache import cache
from django.urls import reverse

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def cache_limpia():
    cache.clear()


def intentar(client, clave, ip="203.0.113.7", usuario="hanner"):
    return client.post(
        reverse("login"),
        {"username": usuario, "password": clave},
        HTTP_X_FORWARDED_FOR=ip,
    )


def test_bloquea_tras_5_fallos_aunque_luego_acierte(client, usuario):
    for _ in range(5):
        assert intentar(client, "mala").status_code == 200
    r = intentar(client, "clave-de-prueba-123")
    assert r.status_code == 200  # sigue en el login: bloqueado
    assert "_auth_user_id" not in client.session


def test_otra_ip_puede_entrar(client, usuario):
    for _ in range(5):
        intentar(client, "mala")
    r = intentar(client, "clave-de-prueba-123", ip="198.51.100.9")
    assert r.status_code == 302


def test_bloqueo_por_usuario_ante_ataque_distribuido(client, usuario):
    for i in range(10):
        intentar(client, "mala", ip=f"198.51.100.{i}")
    r = intentar(client, "clave-de-prueba-123", ip="192.0.2.50")
    assert r.status_code == 200


def test_acierto_limpia_el_contador(client, usuario):
    for _ in range(4):
        intentar(client, "mala")
    assert intentar(client, "clave-de-prueba-123").status_code == 302
    client.logout()
    for _ in range(4):
        intentar(client, "mala")
    assert intentar(client, "clave-de-prueba-123").status_code == 302


def test_admin_tambien_esta_protegido(client, django_user_model):
    django_user_model.objects.create_superuser("jefe", password="clave-de-prueba-123")
    for _ in range(5):
        client.post(
            "/admin/login/",
            {"username": "jefe", "password": "mala"},
            HTTP_X_FORWARDED_FOR="203.0.113.7",
        )
    r = client.post(
        "/admin/login/",
        {"username": "jefe", "password": "clave-de-prueba-123"},
        HTTP_X_FORWARDED_FOR="203.0.113.7",
    )
    assert r.status_code == 200
