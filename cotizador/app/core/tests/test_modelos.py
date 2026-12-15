from datetime import date
from decimal import Decimal

import pytest

from core.models import (
    Cliente,
    Cotizacion,
    Etapa,
    LineaCotizacion,
    Perfil,
    Proyecto,
    RegistroDiario,
    Tarea,
    TipoLinea,
)

pytestmark = pytest.mark.django_db


def test_codigos_correlativos(perfil):
    c = Cliente.objects.create(nombre="X")
    a = Proyecto.objects.create(nombre="A", cliente=c, perfil=perfil)
    b = Proyecto.objects.create(nombre="B", cliente=c, perfil=perfil)
    assert (a.codigo, b.codigo) == ("PRY-001", "PRY-002")


def test_codigo_no_se_repite_si_se_borra_uno_anterior(perfil):
    c = Cliente.objects.create(nombre="X")
    a = Proyecto.objects.create(nombre="A", cliente=c, perfil=perfil)
    Proyecto.objects.create(nombre="B", cliente=c, perfil=perfil)
    a.delete()
    assert Proyecto.objects.create(nombre="C", cliente=c, perfil=perfil).codigo == "PRY-003"


def test_totales_con_iva_12(proyecto):
    cot = Cotizacion.objects.create(proyecto=proyecto)
    LineaCotizacion.objects.create(
        cotizacion=cot,
        tipo=TipoLinea.MATERIAL,
        descripcion="Cable",
        cantidad=3,
        precio_unitario=Decimal("10.50"),
    )
    LineaCotizacion.objects.create(
        cotizacion=cot,
        tipo=TipoLinea.MANO_OBRA,
        descripcion="Instalación",
        cantidad=1,
        precio_unitario=Decimal("200"),
    )
    assert cot.subtotal == Decimal("231.50")
    assert cot.iva == Decimal("27.78")
    assert cot.total == Decimal("259.28")
    assert cot.total_por_tipo(TipoLinea.MATERIAL) == Decimal("31.50")
    assert cot.total_por_tipo(TipoLinea.SERVICIO) == Decimal("0.00")


def test_anticipo(proyecto):
    cot = Cotizacion.objects.create(proyecto=proyecto, anticipo=30)
    LineaCotizacion.objects.create(cotizacion=cot, descripcion="x", precio_unitario=100)
    assert cot.monto_anticipo == Decimal("33.60")  # 30 % de 112.00


def test_redondeo_de_lineas(proyecto):
    cot = Cotizacion.objects.create(proyecto=proyecto)
    linea = LineaCotizacion.objects.create(
        cotizacion=cot, descripcion="x", cantidad=Decimal("0.333"), precio_unitario=Decimal("10")
    )
    assert linea.subtotal == Decimal("3.33")


def test_avance_por_tareas(proyecto):
    assert proyecto.avance == 0
    Tarea.objects.create(proyecto=proyecto, nombre="a", terminada=True)
    Tarea.objects.create(proyecto=proyecto, nombre="b")
    Tarea.objects.create(proyecto=proyecto, nombre="c")
    assert proyecto.avance == 33


def test_avance_de_proyecto_cerrado_sin_tareas(proyecto):
    proyecto.etapa = Etapa.CERRADO
    assert proyecto.avance == 100


@pytest.mark.parametrize(
    ("hoy", "esperado"),
    [(date(2026, 1, 1), 0), (date(2026, 1, 6), 50), (date(2026, 2, 1), 100), (date(2025, 1, 1), 0)],
)
def test_tiempo_transcurrido(proyecto, hoy, esperado):
    proyecto.fecha_inicio = date(2026, 1, 1)
    proyecto.fecha_limite = date(2026, 1, 11)
    assert proyecto.tiempo_transcurrido(hoy) == esperado


def test_tiempo_transcurrido_sin_fechas(proyecto):
    assert proyecto.tiempo_transcurrido() is None


def test_horas_de_bitacora(proyecto):
    RegistroDiario.objects.create(proyecto=proyecto, horas=Decimal("4.5"), descripcion="a")
    RegistroDiario.objects.create(proyecto=proyecto, horas=3, descripcion="b")
    assert proyecto.horas_trabajadas == Decimal("7.5")


def test_solo_un_perfil_predeterminado(perfil):
    perfil.predeterminado = True
    perfil.save()
    otro = Perfil.objects.create(empresa="Otra", encargado="Yo", predeterminado=True)
    perfil.refresh_from_db()
    assert not perfil.predeterminado
    assert Perfil.por_defecto() == otro


def test_iniciales(perfil):
    assert perfil.iniciales == "TH"
