from django.contrib import admin

from . import models

for m in [
    models.Perfil,
    models.Cliente,
    models.VisitaTecnica,
    models.Medicion,
    models.Cotizacion,
    models.LineaCotizacion,
    models.Tarea,
    models.RegistroDiario,
    models.Foto,
    models.ReporteFinal,
]:
    admin.site.register(m)


@admin.register(models.Proyecto)
class ProyectoAdmin(admin.ModelAdmin):
    list_display = ["codigo", "nombre", "cliente", "etapa", "fecha_limite"]
    list_filter = ["etapa"]
    search_fields = ["codigo", "nombre", "cliente__nombre"]
