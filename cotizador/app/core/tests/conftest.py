import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from core.models import Cliente, Perfil, Proyecto, VisitaTecnica


@pytest.fixture(autouse=True)
def media_temporal(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.BLOG_EXPORT_DIR = tmp_path / "blog"
    # En pruebas no hace falta un hash lento y seguro (en producción sí se usa PBKDF2)
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }


@pytest.fixture
def perfil(db):
    return Perfil.objects.create(
        empresa="Taller HC",
        encargado="Hanner C",
        telefono="5555 5555",
        condiciones="Precios incluyen IVA.",
    )


@pytest.fixture
def proyecto(perfil):
    cliente = Cliente.objects.create(nombre="Cliente Uno")
    p = Proyecto.objects.create(nombre="Instalación eléctrica", cliente=cliente, perfil=perfil)
    VisitaTecnica.objects.create(proyecto=p)
    return p


@pytest.fixture
def usuario(django_user_model):
    return django_user_model.objects.create_user("hanner", password="clave-de-prueba-123")


@pytest.fixture
def cliente_web(client, usuario):
    client.force_login(usuario)
    return client


def imagen(nombre="foto.png"):
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "red").save(buf, "PNG")
    return SimpleUploadedFile(nombre, buf.getvalue(), content_type="image/png")
