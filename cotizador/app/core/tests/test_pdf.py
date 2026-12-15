import re
import zlib

import pytest
from django.urls import reverse

from core.models import Cotizacion, Etapa, LineaCotizacion, ReporteFinal

pytestmark = pytest.mark.django_db


@pytest.fixture
def proyecto_completo(proyecto):
    cot = Cotizacion.objects.create(proyecto=proyecto, garantia="6 meses")
    LineaCotizacion.objects.create(cotizacion=cot, descripcion="Cable", precio_unitario=10)
    ReporteFinal.objects.create(proyecto=proyecto, resumen="Listo")
    proyecto.etapa = Etapa.CIERRE
    proyecto.save()
    return proyecto


@pytest.mark.parametrize("vista", ["visita_pdf", "cotizacion_pdf", "avance_pdf", "reporte_pdf"])
def test_pdfs(cliente_web, proyecto_completo, vista):
    r = cliente_web.get(reverse(vista, args=[proyecto_completo.pk]))
    assert r.status_code == 200
    assert r["Content-Type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")


def test_pdf_no_carga_recursos_de_internet():
    from core.pdf import _fetcher

    with pytest.raises(ValueError, match="disallowed protocol"):
        _fetcher().fetch("https://ejemplo.com/rastreador.png")


def test_pdf_incrusta_las_fuentes(proyecto_completo):
    """Las fuentes deben incrustarse (si fallan, WeasyPrint cae a otra sin avisar)."""
    from core.pdf import generar

    contenido = generar(
        "core/pdf/cotizacion.html",
        {
            "proyecto": proyecto_completo,
            "cot": proyecto_completo.cotizacion,
        },
    )
    fuentes = set()
    for flujo in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", contenido, re.S):
        try:
            flujo = zlib.decompress(flujo)
        except zlib.error:
            pass
        fuentes |= {f.split(b"+")[-1] for f in re.findall(rb"/BaseFont\s*/([\w+-]+)", flujo)}
    assert any(f.startswith(b"Inter") for f in fuentes), fuentes
    assert any(f.startswith(b"Pixelify") for f in fuentes), fuentes
