from django import forms
from django.forms import inlineformset_factory

from .models import (
    RIESGOS,
    Cliente,
    Cotizacion,
    LineaCotizacion,
    Medicion,
    Perfil,
    Proyecto,
    RegistroDiario,
    ReporteFinal,
    Tarea,
    VisitaTecnica,
)

IMAGENES = "image/png,image/jpeg,image/webp,image/heic"
LOGOS = "image/png,image/svg+xml,image/jpeg"


class FotosInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class FotosField(forms.ImageField):
    """Campo para subir varias fotos a la vez (desde el celular abre la cámara)."""

    widget = FotosInput

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("required", False)
        kwargs.setdefault("label", "Fotos")
        super().__init__(*args, **kwargs)
        self.widget.attrs.update({"accept": "image/*", "multiple": True})

    def clean(self, data, initial=None):
        if not data:
            return []
        archivos = data if isinstance(data, (list, tuple)) else [data]
        return [super(FotosField, self).clean(f, initial) for f in archivos]


class FechaInput(forms.DateInput):
    input_type = "date"

    def __init__(self, **kwargs):
        super().__init__(format="%Y-%m-%d", **kwargs)


# ─── Configuración ────────────────────────────────────────────────────────────


class PerfilForm(forms.ModelForm):
    class Meta:
        model = Perfil
        fields = [
            "logo",
            "firma",
            "empresa",
            "nit",
            "encargado",
            "cargo",
            "telefono",
            "correo",
            "direccion",
            "sitio_web",
            "moneda",
            "condiciones",
            "predeterminado",
        ]
        widgets = {
            "condiciones": forms.Textarea(attrs={"rows": 4}),
            "logo": forms.ClearableFileInput(attrs={"accept": LOGOS}),
            "firma": forms.ClearableFileInput(attrs={"accept": IMAGENES}),
        }


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ["nombre", "contacto", "telefono", "correo", "direccion", "nit"]


# ─── Proyecto y visita técnica ────────────────────────────────────────────────


class NuevoProyectoForm(forms.Form):
    nombre = forms.CharField(label="Nombre del proyecto", max_length=150)
    cliente = forms.ModelChoiceField(
        Cliente.objects.all(),
        required=False,
        label="Cliente existente",
        empty_label="— Cliente nuevo —",
    )
    cliente_nuevo = forms.CharField(
        label="o nombre del cliente nuevo", max_length=150, required=False
    )
    perfil = forms.ModelChoiceField(Perfil.objects.all(), label="Perfil a cargo del proyecto")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["perfil"].initial = Perfil.por_defecto()

    def clean(self):
        datos = super().clean()
        if not datos.get("cliente") and not datos.get("cliente_nuevo", "").strip():
            raise forms.ValidationError("Elige un cliente o escribe el nombre de uno nuevo.")
        return datos


class ProyectoForm(forms.ModelForm):
    """Datos generales que se editan desde la visita técnica."""

    class Meta:
        model = Proyecto
        fields = ["nombre", "perfil"]


class VisitaForm(forms.ModelForm):
    riesgos = forms.MultipleChoiceField(
        choices=RIESGOS,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Requisitos y riesgos detectados",
    )
    fotos = FotosField(label="Fotos de la visita")

    class Meta:
        model = VisitaTecnica
        fields = [
            "contacto",
            "telefono",
            "direccion",
            "fecha_hora",
            "tecnico",
            "solicitud",
            "condiciones",
            "riesgos",
            "notas_riesgos",
            "recomendaciones",
            "firma_cliente",
        ]
        widgets = {
            "fecha_hora": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "solicitud": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Describe el trabajo que pide, con sus palabras"}
            ),
            "condiciones": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Estado actual, instalaciones existentes, observaciones",
                }
            ),
            "notas_riesgos": forms.Textarea(attrs={"rows": 2}),
            "recomendaciones": forms.Textarea(attrs={"rows": 3}),
            "telefono": forms.TextInput(attrs={"type": "tel", "placeholder": "0000 0000"}),
            "direccion": forms.TextInput(attrs={"placeholder": "Zona, municipio"}),
            "contacto": forms.TextInput(attrs={"placeholder": "Quién atiende la visita"}),
        }


MedicionFormSet = inlineformset_factory(
    VisitaTecnica,
    Medicion,
    fields=["descripcion", "cantidad", "unidad"],
    extra=0,
    can_delete=True,
    widgets={"descripcion": forms.TextInput(attrs={"placeholder": "Ej. largo de pared"})},
)


# ─── Cotización ───────────────────────────────────────────────────────────────


class CotizacionForm(forms.ModelForm):
    class Meta:
        model = Cotizacion
        fields = [
            "fecha_emision",
            "validez_dias",
            "moneda",
            "plazo",
            "anticipo",
            "garantia",
            "condiciones",
            "incluir_firma",
        ]
        widgets = {
            "fecha_emision": FechaInput(),
            "condiciones": forms.Textarea(attrs={"rows": 4}),
            "plazo": forms.TextInput(attrs={"placeholder": "Ej. 3 semanas"}),
            "garantia": forms.TextInput(attrs={"placeholder": "Ej. 6 meses en mano de obra"}),
        }


LineaFormSet = inlineformset_factory(
    Cotizacion,
    LineaCotizacion,
    fields=["tipo", "descripcion", "cantidad", "precio_unitario"],
    extra=0,
    can_delete=True,
    widgets={
        "cantidad": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
        "precio_unitario": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
    },
)


# ─── Avance ───────────────────────────────────────────────────────────────────


class FechasProyectoForm(forms.ModelForm):
    class Meta:
        model = Proyecto
        fields = ["fecha_inicio", "fecha_limite"]
        widgets = {"fecha_inicio": FechaInput(), "fecha_limite": FechaInput()}

    def clean(self):
        datos = super().clean()
        ini, fin = datos.get("fecha_inicio"), datos.get("fecha_limite")
        if ini and fin and fin < ini:
            raise forms.ValidationError("La fecha límite no puede ser antes del inicio.")
        return datos


class TareaForm(forms.ModelForm):
    class Meta:
        model = Tarea
        fields = ["nombre", "semana_inicio", "semana_fin"]

    def clean(self):
        datos = super().clean()
        ini, fin = datos.get("semana_inicio"), datos.get("semana_fin")
        if ini and fin and fin < ini:
            self.add_error("semana_fin", "Debe ser igual o posterior a la semana de inicio.")
        return datos


class RegistroForm(forms.ModelForm):
    fotos = FotosField()

    class Meta:
        model = RegistroDiario
        fields = ["fecha", "horas", "descripcion"]
        widgets = {
            "fecha": FechaInput(),
            "horas": forms.NumberInput(attrs={"step": "0.5", "min": "0", "max": "24"}),
            "descripcion": forms.Textarea(attrs={"rows": 3}),
        }


# ─── Reporte final ────────────────────────────────────────────────────────────


class ReporteForm(forms.ModelForm):
    fotos = FotosField(label="Fotos de la entrega (después)")

    class Meta:
        model = ReporteFinal
        fields = [
            "real_materiales",
            "real_mano_obra",
            "real_servicios",
            "fecha_entrega",
            "resumen",
            "cambios",
            "mantenimiento",
            "garantia",
            "recibido_por",
            "calificacion",
            "publicar_blog",
            "incluir_firma",
        ]
        widgets = {
            "fecha_entrega": FechaInput(),
            "resumen": forms.Textarea(attrs={"rows": 3}),
            "cambios": forms.Textarea(attrs={"rows": 2}),
            "mantenimiento": forms.Textarea(attrs={"rows": 3}),
            "real_materiales": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "real_mano_obra": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "real_servicios": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
        }
        labels = {
            "real_materiales": "Materiales (real)",
            "real_mano_obra": "Mano de obra (real)",
            "real_servicios": "Servicios (real)",
        }
