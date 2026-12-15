"""Convierte la firma dibujada en el navegador (canvas → data URL) en un archivo PNG."""

import base64
import binascii
from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image

MAX_BYTES = 2 * 1024 * 1024


def png_desde_data_url(data_url: str) -> ContentFile:
    _, _, datos = data_url.partition(",")
    try:
        crudo = base64.b64decode(datos, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValidationError("Firma inválida.") from exc
    if len(crudo) > MAX_BYTES:
        raise ValidationError("La firma es demasiado grande.")
    try:
        img = Image.open(BytesIO(crudo))
        img.verify()
    except Exception as exc:  # noqa: BLE001 - Pillow lanza varios tipos
        raise ValidationError("Firma inválida.") from exc
    if img.format != "PNG":
        raise ValidationError("La firma debe ser PNG.")
    return ContentFile(crudo)
