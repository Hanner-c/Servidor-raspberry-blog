from decimal import Decimal

from django import template

register = template.Library()


@register.filter
def dinero(valor, simbolo="Q"):
    """1234.5 → «Q 1,234.50»."""
    try:
        valor = Decimal(valor or 0)
    except (ArithmeticError, TypeError, ValueError):
        return valor
    return f"{simbolo} {valor:,.2f}"


@register.filter
def file_uri(campo):
    """Ruta local de un archivo subido, para usarla dentro de los PDF."""
    try:
        return "file://" + campo.path if campo else ""
    except (ValueError, NotImplementedError):
        return ""


@register.filter
def en_semana(tarea, semana):
    return tarea.semana_inicio <= semana <= tarea.semana_fin
