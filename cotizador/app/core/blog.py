"""Exporta un proyecto terminado al portafolio del blog (Markdown).

Nunca incluye precios ni datos del cliente: solo nombre, fecha, resumen y trabajo realizado.
"""

import re
import unicodedata
from pathlib import Path

from django.conf import settings


def slug(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-") or "proyecto"


def _yaml(texto: str) -> str:
    return '"' + texto.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'


def markdown(proyecto) -> str:
    rep = proyecto.reporte
    fecha = rep.fecha_entrega or proyecto.actualizado.date()
    resumen = (rep.resumen or proyecto.nombre).strip().split("\n")[0][:200]
    partes = [
        "---",
        f"titulo: {_yaml(proyecto.nombre)}",
        f"resumen: {_yaml(resumen)}",
        f"fecha: {fecha.isoformat()}",
        "etiquetas: [Proyecto]",
        "---",
        "",
        "## Trabajo realizado",
        "",
        (rep.resumen or "").strip(),
    ]
    if rep.mantenimiento.strip():
        partes += ["", "## Recomendaciones", "", rep.mantenimiento.strip()]
    return "\n".join(partes).rstrip() + "\n"


def exportar(proyecto) -> Path:
    destino = Path(settings.BLOG_EXPORT_DIR)
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / f"{proyecto.codigo.lower()}-{slug(proyecto.nombre)}.md"
    ruta.write_text(markdown(proyecto), encoding="utf-8")
    return ruta
