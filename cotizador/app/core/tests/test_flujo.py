"""Recorre el flujo completo: visita → cotización → avance → reporte final."""

from decimal import Decimal

import pytest
from django.urls import reverse

from core.models import Cotizacion, Etapa, Foto, Medicion, Proyecto

from .conftest import imagen

pytestmark = pytest.mark.django_db


def formset(prefijo, filas, iniciales=0):
    datos = {
        f"{prefijo}-TOTAL_FORMS": str(len(filas)),
        f"{prefijo}-INITIAL_FORMS": str(iniciales),
        f"{prefijo}-MIN_NUM_FORMS": "0",
        f"{prefijo}-MAX_NUM_FORMS": "1000",
    }
    for i, fila in enumerate(filas):
        for k, v in fila.items():
            datos[f"{prefijo}-{i}-{k}"] = v
    return datos


def test_requiere_iniciar_sesion(client):
    r = client.get(reverse("tablero"))
    assert r.status_code == 302 and "/login/" in r.url


def test_media_requiere_iniciar_sesion(client):
    r = client.get("/media/proyectos/x.png")
    assert r.status_code == 302


def test_media_no_permite_salir_de_la_carpeta(cliente_web):
    assert cliente_web.get("/media/../settings.py").status_code == 404


def test_sin_perfil_manda_a_crearlo(cliente_web):
    r = cliente_web.get(reverse("nuevo_proyecto"))
    assert r.url == reverse("perfil_nuevo")


def test_primer_perfil_queda_predeterminado(cliente_web):
    r = cliente_web.post(
        reverse("perfil_nuevo"),
        {
            "empresa": "Mi empresa",
            "encargado": "Hanner",
            "moneda": "GTQ",
        },
    )
    assert r.status_code == 302
    from core.models import Perfil

    assert Perfil.objects.get().predeterminado


def test_flujo_completo(cliente_web, perfil, settings):
    # Nuevo proyecto con cliente nuevo
    r = cliente_web.post(
        reverse("nuevo_proyecto"),
        {
            "nombre": "Iluminación bodega",
            "cliente_nuevo": "Ferretería López",
            "perfil": perfil.pk,
        },
    )
    p = Proyecto.objects.get()
    assert r.url == reverse("visita", args=[p.pk])
    assert p.codigo == "PRY-001" and p.etapa == Etapa.VISITA

    # No se puede saltar a la cotización antes de tiempo
    assert cliente_web.get(reverse("cotizacion", args=[p.pk])).url == reverse("visita", args=[p.pk])

    # Visita técnica con mediciones y fotos → crear cotización
    datos = {
        "p-nombre": p.nombre,
        "p-perfil": perfil.pk,
        "contacto": "Sr. López",
        "solicitud": "Cambiar lámparas",
        "riesgos": ["altura", "energia"],
        "fotos": [imagen("a.png"), imagen("b.png")],
        "crear_cotizacion": "1",
        **formset(
            "med",
            [
                {"descripcion": "Lámparas", "cantidad": "12", "unidad": "unidad"},
                {"descripcion": "Cable", "cantidad": "40", "unidad": "m"},
            ],
        ),
    }
    r = cliente_web.post(reverse("visita", args=[p.pk]), datos)
    assert r.url == reverse("cotizacion", args=[p.pk])
    p.refresh_from_db()
    assert p.etapa == Etapa.COTIZACION
    assert p.visita.riesgos == ["altura", "energia"]
    assert Medicion.objects.count() == 2
    assert p.fotos.filter(categoria=Foto.Categoria.VISITA).count() == 2

    # La cotización nace con las mediciones como líneas y las condiciones del perfil
    cot = Cotizacion.objects.get()
    assert cot.codigo == "COT-001"
    assert cot.condiciones == "Precios incluyen IVA."
    lineas = list(cot.lineas.values_list("descripcion", "cantidad"))
    assert lineas == [("Lámparas", Decimal("12.00")), ("Cable", Decimal("40.00"))]

    # Poner precios y aprobar
    ids = list(cot.lineas.values_list("pk", flat=True))
    datos = {
        "fecha_emision": "2026-12-15",
        "validez_dias": "15",
        "moneda": "GTQ",
        "anticipo": "50",
        "plazo": "2 semanas",
        "garantia": "6 meses",
        "condiciones": "",
        "incluir_firma": "on",
        "aprobar": "1",
        **formset(
            "lin",
            [
                {
                    "id": ids[0],
                    "tipo": "material",
                    "descripcion": "Lámparas",
                    "cantidad": "12",
                    "precio_unitario": "85",
                },
                {
                    "id": ids[1],
                    "tipo": "material",
                    "descripcion": "Cable",
                    "cantidad": "40",
                    "precio_unitario": "6.5",
                    "DELETE": "on",
                },
                {
                    "tipo": "mano_obra",
                    "descripcion": "Instalación",
                    "cantidad": "1",
                    "precio_unitario": "500",
                },
            ],
            iniciales=2,
        ),
    }
    r = cliente_web.post(reverse("cotizacion", args=[p.pk]), datos)
    assert r.url == reverse("avance", args=[p.pk])
    cot.refresh_from_db()
    assert cot.estado == Cotizacion.Estado.APROBADA
    assert cot.lineas.count() == 2
    assert cot.total == Decimal("1702.40")  # (1020 + 500) × 1.12
    p.refresh_from_db()
    assert p.etapa == Etapa.EJECUCION and p.fecha_inicio is not None

    # Avance: tareas, marcar terminada, bitácora
    url = reverse("avance", args=[p.pk])
    cliente_web.post(
        url,
        {"accion": "tarea", "t-nombre": "Desmontar", "t-semana_inicio": "1", "t-semana_fin": "1"},
    )
    cliente_web.post(
        url,
        {"accion": "tarea", "t-nombre": "Instalar", "t-semana_inicio": "1", "t-semana_fin": "2"},
    )
    tarea = p.tareas.first()
    cliente_web.post(reverse("tarea_toggle", args=[p.pk, tarea.pk]))
    assert p.avance == 50
    cliente_web.post(
        url,
        {
            "accion": "registro",
            "r-fecha": "2026-12-16",
            "r-horas": "6",
            "r-descripcion": "Desmontaje",
            "r-fotos": [imagen()],
        },
    )
    assert p.horas_trabajadas == Decimal("6")
    assert p.fotos.filter(categoria=Foto.Categoria.BITACORA).count() == 1
    assert cliente_web.get(url).status_code == 200

    # Terminar → reporte final (hereda la garantía) → cerrar y publicar en el blog
    r = cliente_web.post(url, {"accion": "terminar"})
    assert r.url == reverse("reporte", args=[p.pk])
    p.refresh_from_db()
    assert p.reporte.garantia == "6 meses"
    r = cliente_web.post(
        reverse("reporte", args=[p.pk]),
        {
            "real_materiales": "1100",
            "real_mano_obra": "500",
            "real_servicios": "0",
            "fecha_entrega": "2026-12-20",
            "resumen": "Se cambiaron 12 lámparas LED.",
            "garantia": "6 meses",
            "recibido_por": "Sr. López",
            "calificacion": "5",
            "publicar_blog": "on",
            "incluir_firma": "on",
            "cerrar": "1",
        },
    )
    assert r.url == reverse("tablero")
    p.refresh_from_db()
    assert p.etapa == Etapa.CERRADO

    exportado = next(settings.BLOG_EXPORT_DIR.glob("*.md")).read_text()
    assert "Iluminación bodega" in exportado
    assert "López" not in exportado and "1100" not in exportado  # sin cliente ni precios


def test_paginas_cargan(cliente_web, proyecto):
    for nombre in ["tablero", "clientes", "perfiles", "nuevo_proyecto"]:
        assert cliente_web.get(reverse(nombre)).status_code == 200
    assert cliente_web.get(reverse("seccion", args=["avance"])).status_code == 200
    assert cliente_web.get(reverse("seccion", args=["nada"])).status_code == 404
    assert cliente_web.get(reverse("visita", args=[proyecto.pk])).status_code == 200


def test_busqueda_en_tablero(cliente_web, proyecto):
    assert proyecto.nombre in cliente_web.get(reverse("tablero"), {"q": "cliente uno"}).text
    assert proyecto.nombre not in cliente_web.get(reverse("tablero"), {"q": "zzz"}).text


def test_aprobar_sin_lineas_no_avanza(cliente_web, proyecto):
    proyecto.etapa = Etapa.COTIZACION
    proyecto.save()
    Cotizacion.objects.create(proyecto=proyecto)
    datos = {
        "fecha_emision": "2026-12-15",
        "validez_dias": "15",
        "moneda": "GTQ",
        "anticipo": "50",
        "aprobar": "1",
        **formset("lin", []),
    }
    cliente_web.post(reverse("cotizacion", args=[proyecto.pk]), datos)
    proyecto.refresh_from_db()
    assert proyecto.etapa == Etapa.COTIZACION


def test_firma_dibujada(cliente_web, perfil):
    import base64

    png = base64.b64encode(imagen().read()).decode()
    cliente_web.post(
        reverse("perfil", args=[perfil.pk]),
        {
            "empresa": perfil.empresa,
            "encargado": perfil.encargado,
            "moneda": "GTQ",
            "firma_dibujada": f"data:image/png;base64,{png}",
        },
    )
    perfil.refresh_from_db()
    assert perfil.firma.name.endswith(".png")


def test_borrar_foto_no_redirige_fuera_del_sitio(cliente_web, proyecto):
    from core.models import Foto

    foto = Foto.objects.create(proyecto=proyecto, categoria="visita", imagen=imagen())
    r = cliente_web.post(
        reverse("foto_borrar", args=[foto.pk]), {"volver": "https://sitio-malo.com/"}
    )
    assert r.url == reverse("tablero")
    assert not Foto.objects.exists()


def test_logo_lleva_al_blog(cliente_web, settings):
    settings.BLOG_URL = "https://blog.ejemplo/"
    html = cliente_web.get(reverse("tablero")).text
    assert 'href="https://blog.ejemplo/"' in html
