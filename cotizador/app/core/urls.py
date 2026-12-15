from django.urls import path

from . import views

urlpatterns = [
    path("", views.tablero, name="tablero"),
    path("seccion/<slug:seccion>/", views.tablero, name="seccion"),
    path("proyectos/nuevo/", views.nuevo_proyecto, name="nuevo_proyecto"),
    path("proyectos/<int:pk>/visita/", views.visita, name="visita"),
    path("proyectos/<int:pk>/visita.pdf", views.visita_pdf, name="visita_pdf"),
    path("proyectos/<int:pk>/cotizacion/", views.cotizacion, name="cotizacion"),
    path("proyectos/<int:pk>/cotizacion.pdf", views.cotizacion_pdf, name="cotizacion_pdf"),
    path("proyectos/<int:pk>/avance/", views.avance, name="avance"),
    path("proyectos/<int:pk>/avance.pdf", views.avance_pdf, name="avance_pdf"),
    path(
        "proyectos/<int:pk>/tareas/<int:tarea_id>/toggle/", views.tarea_toggle, name="tarea_toggle"
    ),
    path(
        "proyectos/<int:pk>/tareas/<int:tarea_id>/borrar/", views.tarea_borrar, name="tarea_borrar"
    ),
    path("proyectos/<int:pk>/tareas/<int:tarea_id>/fotos/", views.tarea_fotos, name="tarea_fotos"),
    path("proyectos/<int:pk>/reporte/", views.reporte, name="reporte"),
    path("proyectos/<int:pk>/reporte.pdf", views.reporte_pdf, name="reporte_pdf"),
    path("fotos/<int:foto_id>/borrar/", views.foto_borrar, name="foto_borrar"),
    path("clientes/", views.clientes, name="clientes"),
    path("clientes/nuevo/", views.cliente_editar, name="cliente_nuevo"),
    path("clientes/<int:pk>/", views.cliente_editar, name="cliente"),
    path("perfiles/", views.perfiles, name="perfiles"),
    path("perfiles/nuevo/", views.perfil_nuevo, name="perfil_nuevo"),
    path("perfiles/<int:pk>/", views.perfiles, name="perfil"),
    path("media/<path:ruta>", views.media, name="media"),
]
