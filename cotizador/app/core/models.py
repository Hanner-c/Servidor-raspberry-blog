"""Modelo de datos del Cotizador.

Flujo de un proyecto: visita técnica → cotización → avance (ejecución) → reporte final.
El perfil elegido en la visita técnica se mantiene en todos los documentos del proyecto.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import Sum
from django.urls import reverse

IVA = Decimal("0.12")
CENTAVO = Decimal("0.01")


def redondear(valor: Decimal) -> Decimal:
    return Decimal(valor).quantize(CENTAVO, rounding=ROUND_HALF_UP)


class Moneda(models.TextChoices):
    GTQ = "GTQ", "Quetzales (Q)"
    USD = "USD", "Dólares (US$)"


SIMBOLO = {Moneda.GTQ: "Q", Moneda.USD: "US$"}


# ─── Configuración ────────────────────────────────────────────────────────────


class Perfil(models.Model):
    """Quién emite los documentos: empresa, encargado, logo y firma."""

    empresa = models.CharField("nombre de la empresa", max_length=120)
    nit = models.CharField("NIT", max_length=20, blank=True)
    encargado = models.CharField("encargado del proyecto", max_length=120)
    cargo = models.CharField(max_length=80, blank=True)
    telefono = models.CharField("teléfono de contacto", max_length=30, blank=True)
    correo = models.EmailField(blank=True)
    direccion = models.CharField("dirección", max_length=200, blank=True)
    sitio_web = models.CharField("sitio web o redes", max_length=200, blank=True)
    logo = models.ImageField("logo para documentos", upload_to="perfiles/", blank=True)
    firma = models.ImageField("firma virtual", upload_to="perfiles/", blank=True)
    moneda = models.CharField(
        "moneda por defecto", max_length=3, choices=Moneda.choices, default=Moneda.GTQ
    )
    condiciones = models.TextField("condiciones por defecto en cotizaciones", blank=True)
    predeterminado = models.BooleanField(
        "usar como perfil predeterminado en proyectos nuevos", default=False
    )

    class Meta:
        ordering = ["-predeterminado", "empresa"]
        verbose_name_plural = "perfiles"

    def __str__(self):
        return f"{self.empresa} · {self.encargado}"

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.predeterminado:
                Perfil.objects.exclude(pk=self.pk).update(predeterminado=False)
            super().save(*args, **kwargs)

    @property
    def iniciales(self) -> str:
        partes = [p for p in self.empresa.replace("[", "").split() if p[:1].isalnum()]
        return "".join(p[0] for p in partes[:2]).upper() or "?"

    @classmethod
    def por_defecto(cls):
        return cls.objects.order_by("-predeterminado", "pk").first()


class Cliente(models.Model):
    nombre = models.CharField("nombre o empresa", max_length=150)
    contacto = models.CharField("persona de contacto", max_length=120, blank=True)
    telefono = models.CharField("teléfono", max_length=30, blank=True)
    correo = models.EmailField(blank=True)
    direccion = models.CharField("dirección", max_length=200, blank=True)
    nit = models.CharField("NIT", max_length=20, blank=True, default="CF")

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


# ─── Proyecto ─────────────────────────────────────────────────────────────────


class Etapa(models.IntegerChoices):
    VISITA = 1, "Visita técnica"
    COTIZACION = 2, "Cotización"
    EJECUCION = 3, "Ejecución"
    CIERRE = 4, "Cierre"
    CERRADO = 5, "Cerrado"


class Proyecto(models.Model):
    codigo = models.CharField(max_length=12, unique=True, editable=False)
    nombre = models.CharField("nombre del proyecto", max_length=150)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="proyectos")
    perfil = models.ForeignKey(
        Perfil,
        on_delete=models.PROTECT,
        related_name="proyectos",
        verbose_name="perfil a cargo del proyecto",
    )
    etapa = models.PositiveSmallIntegerField(choices=Etapa.choices, default=Etapa.VISITA)
    fecha_inicio = models.DateField("inicio", null=True, blank=True)
    fecha_limite = models.DateField("fecha límite", null=True, blank=True)
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado"]

    def __str__(self):
        return f"{self.codigo} · {self.nombre}"

    def save(self, *args, **kwargs):
        if not self.codigo:
            self.codigo = siguiente_codigo(Proyecto, "PRY")
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse(URL_ETAPA[min(self.etapa, Etapa.CIERRE)], args=[self.pk])

    # Avance
    @property
    def avance(self) -> int:
        """Porcentaje de tareas terminadas (0–100)."""
        total = self.tareas.count()
        if not total:
            return 100 if self.etapa == Etapa.CERRADO else 0
        hechas = self.tareas.filter(terminada=True).count()
        return round(hechas * 100 / total)

    def tiempo_transcurrido(self, hoy: date | None = None) -> int | None:
        """Porcentaje del plazo (inicio → fecha límite) que ya pasó."""
        if not (self.fecha_inicio and self.fecha_limite):
            return None
        hoy = hoy or date.today()
        plazo = (self.fecha_limite - self.fecha_inicio).days
        if plazo <= 0:
            return 100
        pasado = (hoy - self.fecha_inicio).days
        return max(0, min(100, round(pasado * 100 / plazo)))

    @property
    def horas_trabajadas(self) -> Decimal:
        return self.registros.aggregate(t=Sum("horas"))["t"] or Decimal("0")


URL_ETAPA = {
    Etapa.VISITA: "visita",
    Etapa.COTIZACION: "cotizacion",
    Etapa.EJECUCION: "avance",
    Etapa.CIERRE: "reporte",
}


def siguiente_codigo(modelo, prefijo: str) -> str:
    """PRY-001, PRY-002… Se basa en el último código, no en el conteo (por si se borran)."""
    ultimo = (
        modelo.objects.filter(codigo__startswith=f"{prefijo}-")
        .order_by("-codigo")
        .values_list("codigo", flat=True)
        .first()
    )
    n = int(ultimo.split("-")[1]) + 1 if ultimo else 1
    return f"{prefijo}-{n:03d}"


# ─── Etapa 1: visita técnica ──────────────────────────────────────────────────


RIESGOS = [
    ("altura", "Trabajo en altura"),
    ("permisos", "Requiere permisos"),
    ("energia", "Corte de energía"),
    ("acceso", "Acceso restringido"),
    ("epp", "Equipo de protección especial"),
    ("otro", "Otro (anotar abajo)"),
]


class VisitaTecnica(models.Model):
    proyecto = models.OneToOneField(Proyecto, on_delete=models.CASCADE, related_name="visita")
    contacto = models.CharField("persona de contacto", max_length=120, blank=True)
    telefono = models.CharField("teléfono", max_length=30, blank=True)
    direccion = models.CharField("dirección", max_length=200, blank=True)
    fecha_hora = models.DateTimeField("fecha y hora", null=True, blank=True)
    tecnico = models.CharField("técnico responsable", max_length=120, blank=True)
    solicitud = models.TextField("qué solicita el cliente", blank=True)
    condiciones = models.TextField("condiciones encontradas", blank=True)
    riesgos = models.JSONField("requisitos y riesgos detectados", default=list, blank=True)
    notas_riesgos = models.TextField("notas sobre riesgos", blank=True)
    recomendaciones = models.TextField("recomendaciones del técnico", blank=True)
    firma_cliente = models.CharField("firma o nombre del cliente", max_length=120, blank=True)

    class Meta:
        verbose_name = "visita técnica"
        verbose_name_plural = "visitas técnicas"

    def __str__(self):
        return f"Visita {self.proyecto.codigo}"

    @property
    def riesgos_texto(self) -> list[str]:
        nombres = dict(RIESGOS)
        return [nombres[r] for r in self.riesgos if r in nombres]


class Unidad(models.TextChoices):
    M = "m", "m"
    M2 = "m2", "m²"
    UNIDAD = "unidad", "unidad"
    PUNTO = "punto", "punto"


class Medicion(models.Model):
    visita = models.ForeignKey(VisitaTecnica, on_delete=models.CASCADE, related_name="mediciones")
    descripcion = models.CharField("medición / elemento", max_length=150)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    unidad = models.CharField(max_length=10, choices=Unidad.choices, default=Unidad.M)

    class Meta:
        ordering = ["pk"]
        verbose_name = "medición"
        verbose_name_plural = "mediciones"

    def __str__(self):
        return f"{self.descripcion}: {self.cantidad} {self.get_unidad_display()}"


# ─── Etapa 2: cotización ──────────────────────────────────────────────────────


class Cotizacion(models.Model):
    class Estado(models.TextChoices):
        BORRADOR = "borrador", "Borrador"
        ENVIADA = "enviada", "Enviada"
        APROBADA = "aprobada", "Aprobada"

    proyecto = models.OneToOneField(Proyecto, on_delete=models.CASCADE, related_name="cotizacion")
    codigo = models.CharField(max_length=12, unique=True, editable=False)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.BORRADOR)
    fecha_emision = models.DateField("fecha de emisión", default=date.today)
    validez_dias = models.PositiveSmallIntegerField(
        "válida por", choices=[(15, "15 días"), (30, "30 días")], default=15
    )
    moneda = models.CharField(max_length=3, choices=Moneda.choices, default=Moneda.GTQ)
    plazo = models.CharField("plazo de ejecución", max_length=80, blank=True)
    anticipo = models.PositiveSmallIntegerField(
        choices=[(50, "50 %"), (30, "30 %"), (0, "Sin anticipo")], default=50
    )
    garantia = models.CharField("garantía", max_length=120, blank=True)
    condiciones = models.TextField("condiciones y notas", blank=True)
    incluir_firma = models.BooleanField("incluir firma en el PDF", default=True)

    class Meta:
        verbose_name = "cotización"
        verbose_name_plural = "cotizaciones"

    def __str__(self):
        return self.codigo

    def save(self, *args, **kwargs):
        if not self.codigo:
            self.codigo = siguiente_codigo(Cotizacion, "COT")
        super().save(*args, **kwargs)

    @property
    def simbolo(self) -> str:
        return SIMBOLO[self.moneda]

    def total_por_tipo(self, tipo: str) -> Decimal:
        return redondear(sum((x.subtotal for x in self.lineas.all() if x.tipo == tipo), Decimal(0)))

    @property
    def subtotal(self) -> Decimal:
        return redondear(sum((x.subtotal for x in self.lineas.all()), Decimal(0)))

    @property
    def iva(self) -> Decimal:
        return redondear(self.subtotal * IVA)

    @property
    def total(self) -> Decimal:
        return self.subtotal + self.iva

    @property
    def monto_anticipo(self) -> Decimal:
        return redondear(self.total * self.anticipo / 100)


class TipoLinea(models.TextChoices):
    MATERIAL = "material", "Material"
    MANO_OBRA = "mano_obra", "Mano de obra"
    SERVICIO = "servicio", "Servicio"


class LineaCotizacion(models.Model):
    cotizacion = models.ForeignKey(Cotizacion, on_delete=models.CASCADE, related_name="lineas")
    tipo = models.CharField(max_length=10, choices=TipoLinea.choices, default=TipoLinea.MATERIAL)
    descripcion = models.CharField("descripción", max_length=200)
    cantidad = models.DecimalField(
        max_digits=10, decimal_places=2, default=1, validators=[MinValueValidator(0)]
    )
    precio_unitario = models.DecimalField(
        "precio unit.",
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        ordering = ["pk"]
        verbose_name = "línea"

    def __str__(self):
        return self.descripcion

    @property
    def subtotal(self) -> Decimal:
        return redondear((self.cantidad or 0) * (self.precio_unitario or 0))


# ─── Etapa 3: avance ──────────────────────────────────────────────────────────


class Tarea(models.Model):
    proyecto = models.ForeignKey(Proyecto, on_delete=models.CASCADE, related_name="tareas")
    nombre = models.CharField(max_length=150)
    semana_inicio = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1), MaxValueValidator(52)]
    )
    semana_fin = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1), MaxValueValidator(52)]
    )
    terminada = models.BooleanField(default=False)

    class Meta:
        ordering = ["semana_inicio", "pk"]

    def __str__(self):
        return self.nombre


class RegistroDiario(models.Model):
    """Una entrada de la bitácora."""

    proyecto = models.ForeignKey(Proyecto, on_delete=models.CASCADE, related_name="registros")
    fecha = models.DateField(default=date.today)
    horas = models.DecimalField(
        "horas trabajadas",
        max_digits=5,
        decimal_places=1,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(24)],
    )
    descripcion = models.TextField("qué se hizo")

    class Meta:
        ordering = ["-fecha", "-pk"]
        verbose_name = "registro diario"
        verbose_name_plural = "bitácora"

    def __str__(self):
        return f"{self.fecha} · {self.horas} h"


# ─── Fotos (de cualquier etapa) ───────────────────────────────────────────────


def ruta_foto(instancia, nombre):
    return f"proyectos/{instancia.proyecto.codigo}/{instancia.categoria}/{nombre}"


class Foto(models.Model):
    class Categoria(models.TextChoices):
        VISITA = "visita", "Visita técnica (antes)"
        TAREA = "tarea", "Tarea"
        BITACORA = "bitacora", "Bitácora"
        ENTREGA = "entrega", "Entrega (después)"

    proyecto = models.ForeignKey(Proyecto, on_delete=models.CASCADE, related_name="fotos")
    categoria = models.CharField(max_length=10, choices=Categoria.choices)
    tarea = models.ForeignKey(
        Tarea, on_delete=models.CASCADE, null=True, blank=True, related_name="fotos"
    )
    registro = models.ForeignKey(
        RegistroDiario, on_delete=models.CASCADE, null=True, blank=True, related_name="fotos"
    )
    imagen = models.ImageField(upload_to=ruta_foto)
    subida = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["subida"]

    def __str__(self):
        return self.imagen.name


# ─── Etapa 4: reporte final ───────────────────────────────────────────────────


class ReporteFinal(models.Model):
    class Calificacion(models.IntegerChoices):
        EXCELENTE = 5, "5, excelente"
        BUENO = 4, "4, bueno"
        REGULAR = 3, "3, regular"
        MALO = 2, "2 o menos"

    proyecto = models.OneToOneField(Proyecto, on_delete=models.CASCADE, related_name="reporte")
    real_materiales = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    real_mano_obra = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    real_servicios = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    fecha_entrega = models.DateField("fecha de entrega real", null=True, blank=True)
    resumen = models.TextField("resumen de lo realizado", blank=True)
    cambios = models.TextField("cambios respecto a la cotización", blank=True)
    mantenimiento = models.TextField("recomendaciones de mantenimiento", blank=True)
    garantia = models.CharField("garantía", max_length=200, blank=True)
    recibido_por = models.CharField("recibido conforme por", max_length=120, blank=True)
    calificacion = models.PositiveSmallIntegerField(
        "calificación del cliente", choices=Calificacion.choices, null=True, blank=True
    )
    publicar_blog = models.BooleanField(
        "publicar este proyecto en mi portafolio del blog (sin precios ni datos del cliente)",
        default=False,
    )
    incluir_firma = models.BooleanField("incluir firma en el PDF", default=True)

    class Meta:
        verbose_name = "reporte final"
        verbose_name_plural = "reportes finales"

    def __str__(self):
        return f"Reporte {self.proyecto.codigo}"

    @property
    def real_total(self) -> Decimal:
        return redondear(self.real_materiales + self.real_mano_obra + self.real_servicios)
