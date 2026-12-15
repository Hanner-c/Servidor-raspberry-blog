"""Genera los PDF a partir de plantillas HTML con WeasyPrint."""

from django.conf import settings
from django.contrib.staticfiles import finders
from django.http import HttpResponse
from django.template.loader import render_to_string


def _fetcher():
    """Solo permite leer archivos locales (fotos, logos, fuentes): nunca internet."""
    from weasyprint.urls import URLFetcher

    return URLFetcher(allowed_protocols={"file", "data"}, allow_redirects=False)


def generar(plantilla: str, contexto: dict) -> bytes:
    from weasyprint import HTML  # import tardío: es pesado y solo se usa aquí

    contexto = {**contexto, "fuentes": finders.find("core/fuentes") or ""}
    html = render_to_string(plantilla, contexto)
    return HTML(string=html, base_url=str(settings.MEDIA_ROOT), url_fetcher=_fetcher()).write_pdf()


def respuesta(plantilla: str, nombre: str, contexto: dict) -> HttpResponse:
    resp = HttpResponse(generar(plantilla, contexto), content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="{nombre}"'
    return resp
