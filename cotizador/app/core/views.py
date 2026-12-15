from datetime import date
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils._os import safe_join
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import blog, pdf
from .firmas import png_desde_data_url
from .forms import (
    ClienteForm,
    CotizacionForm,
    FechasProyectoForm,
    FotosField,
    LineaFormSet,
    MedicionFormSet,
    NuevoProyectoForm,
    PerfilForm,
    ProyectoForm,
    RegistroForm,
    ReporteForm,
    TareaForm,
    VisitaForm,
)
from .models import (
    Cliente,
    Cotizacion,
    Etapa,
    Foto,
    LineaCotizacion,
    Perfil,
    Proyecto,
    ReporteFinal,
    Tarea,
    TipoLinea,
    VisitaTecnica,
)

SECCIONES = {
    "visitas": (Etapa.VISITA, "Visitas técnicas"),
    "cotizaciones": (Etapa.COTIZACION, "Cotizaciones"),
    "avance": (Etapa.EJECUCION, "Avance"),
    "reportes": (Etapa.CIERRE, "Reportes finales"),
}


def guardar_fotos(proyecto, archivos, categoria, **extra):
    for archivo in archivos:
        Foto.objects.create(proyecto=proyecto, categoria=categoria, imagen=archivo, **extra)
    return len(archivos)


def exigir_etapa(proyecto, minima):
    """Si el proyecto todavía no llegó a esta etapa, devuelve un redirect a su etapa actual."""
    if proyecto.etapa < minima:
        return redirect(proyecto.get_absolute_url())
    return None


# ─── Tablero ──────────────────────────────────────────────────────────────────


def tablero(request, seccion=None):
    proyectos = Proyecto.objects.select_related("cliente").annotate(
        n_tareas=Count("tareas", distinct=True),
        n_hechas=Count("tareas", filter=Q(tareas__terminada=True), distinct=True),
    )
    conteos = dict(Proyecto.objects.values_list("etapa").annotate(n=Count("pk")))

    etapa = None
    if seccion:
        if seccion not in SECCIONES:
            raise Http404
        etapa, _ = SECCIONES[seccion]
    elif request.GET.get("etapa", "").isdigit():
        etapa = int(request.GET["etapa"])

    q = request.GET.get("q", "").strip()
    if etapa:
        proyectos = proyectos.filter(etapa=etapa)
    if q:
        proyectos = proyectos.filter(
            Q(codigo__icontains=q) | Q(nombre__icontains=q) | Q(cliente__nombre__icontains=q)
        )

    filas = []
    for p in proyectos:
        pct = (
            round(p.n_hechas * 100 / p.n_tareas)
            if p.n_tareas
            else (100 if p.etapa == Etapa.CERRADO else 0)
        )
        filas.append((p, pct))

    etapas = [
        {
            "n": e.value,
            "label": e.label,
            "count": conteos.get(e.value, 0),
            "activa": etapa == e.value,
        }
        for e in (Etapa.VISITA, Etapa.COTIZACION, Etapa.EJECUCION, Etapa.CIERRE)
    ]
    filtro = dict(Etapa.choices).get(etapa, "todos los proyectos")
    return render(
        request,
        "core/tablero.html",
        {
            "filas": filas,
            "etapas": etapas,
            "q": q,
            "filtro": filtro,
            "etapa": etapa,
            "seccion": seccion or "proyectos",
            "hay_perfiles": Perfil.objects.exists(),
            "cerrados": conteos.get(Etapa.CERRADO, 0),
        },
    )


def nuevo_proyecto(request):
    if not Perfil.objects.exists():
        messages.info(request, "Primero crea un perfil: es quien emite los documentos.")
        return redirect("perfil_nuevo")
    form = NuevoProyectoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        with transaction.atomic():
            cliente = d["cliente"] or Cliente.objects.create(nombre=d["cliente_nuevo"].strip())
            proyecto = Proyecto.objects.create(
                nombre=d["nombre"], cliente=cliente, perfil=d["perfil"]
            )
            VisitaTecnica.objects.create(
                proyecto=proyecto,
                contacto=cliente.contacto,
                telefono=cliente.telefono,
                direccion=cliente.direccion,
                tecnico=d["perfil"].encargado,
            )
        messages.success(request, f"Proyecto {proyecto.codigo} creado.")
        return redirect("visita", proyecto.pk)
    return render(request, "core/nuevo_proyecto.html", {"form": form, "seccion": "proyectos"})


# ─── Etapa 1: visita técnica ──────────────────────────────────────────────────


def visita(request, pk):
    proyecto = get_object_or_404(Proyecto.objects.select_related("cliente", "perfil"), pk=pk)
    visita, _ = VisitaTecnica.objects.get_or_create(proyecto=proyecto)
    bloqueado = proyecto.etapa > Etapa.VISITA  # el perfil queda fijado al pasar a cotización

    if request.method == "POST":
        pform = ProyectoForm(request.POST, instance=proyecto, prefix="p")
        if bloqueado:
            pform.fields["perfil"].disabled = True
        form = VisitaForm(request.POST, request.FILES, instance=visita)
        mediciones = MedicionFormSet(request.POST, instance=visita, prefix="med")
        if pform.is_valid() and form.is_valid() and mediciones.is_valid():
            with transaction.atomic():
                pform.save()
                form.save()
                mediciones.save()
                guardar_fotos(proyecto, form.cleaned_data["fotos"], Foto.Categoria.VISITA)
            if "crear_cotizacion" in request.POST and not bloqueado:
                return crear_cotizacion(request, proyecto)
            messages.success(request, "Visita técnica guardada.")
            return redirect("visita", pk)
        messages.error(request, "Revisa los campos marcados.")
    else:
        pform = ProyectoForm(instance=proyecto, prefix="p")
        if bloqueado:
            pform.fields["perfil"].disabled = True
        form = VisitaForm(instance=visita)
        mediciones = MedicionFormSet(instance=visita, prefix="med")

    return render(
        request,
        "core/visita.html",
        {
            "proyecto": proyecto,
            "visita": visita,
            "form": form,
            "pform": pform,
            "mediciones": mediciones,
            "bloqueado": bloqueado,
            "seccion": "visitas",
            "fotos": proyecto.fotos.filter(categoria=Foto.Categoria.VISITA),
        },
    )


def crear_cotizacion(request, proyecto):
    """Pasa a la etapa 2. Cada medición de la visita se vuelve una línea de material."""
    perfil = proyecto.perfil
    with transaction.atomic():
        cot, creada = Cotizacion.objects.get_or_create(
            proyecto=proyecto,
            defaults={"moneda": perfil.moneda, "condiciones": perfil.condiciones},
        )
        if creada:
            LineaCotizacion.objects.bulk_create(
                [
                    LineaCotizacion(
                        cotizacion=cot,
                        tipo=TipoLinea.MATERIAL,
                        descripcion=m.descripcion,
                        cantidad=m.cantidad or 1,
                        precio_unitario=0,
                    )
                    for m in proyecto.visita.mediciones.all()
                ]
            )
        proyecto.etapa = max(proyecto.etapa, Etapa.COTIZACION)
        proyecto.save(update_fields=["etapa", "actualizado"])
    messages.success(request, f"Cotización {cot.codigo} creada con los datos de la visita.")
    return redirect("cotizacion", proyecto.pk)


# ─── Etapa 2: cotización ──────────────────────────────────────────────────────


def cotizacion(request, pk):
    proyecto = get_object_or_404(Proyecto.objects.select_related("cliente", "perfil"), pk=pk)
    if r := exigir_etapa(proyecto, Etapa.COTIZACION):
        return r
    cot = get_object_or_404(Cotizacion, proyecto=proyecto)

    if request.method == "POST":
        form = CotizacionForm(request.POST, instance=cot)
        lineas = LineaFormSet(request.POST, instance=cot, prefix="lin")
        if form.is_valid() and lineas.is_valid():
            with transaction.atomic():
                cot = form.save()
                lineas.save()
                if "enviada" in request.POST and cot.estado == Cotizacion.Estado.BORRADOR:
                    cot.estado = Cotizacion.Estado.ENVIADA
                    cot.save(update_fields=["estado"])
                    messages.success(request, "Cotización marcada como enviada.")
                elif "aprobar" in request.POST:
                    if not cot.lineas.exists():
                        messages.error(request, "Agrega al menos una línea antes de aprobar.")
                        return redirect("cotizacion", pk)
                    cot.estado = Cotizacion.Estado.APROBADA
                    cot.save(update_fields=["estado"])
                    proyecto.etapa = max(proyecto.etapa, Etapa.EJECUCION)
                    proyecto.fecha_inicio = proyecto.fecha_inicio or date.today()
                    proyecto.save(update_fields=["etapa", "fecha_inicio", "actualizado"])
                    messages.success(request, "Cotización aprobada. ¡Proyecto en marcha!")
                    return redirect("avance", pk)
                else:
                    messages.success(request, "Cotización guardada.")
            return redirect("cotizacion", pk)
        messages.error(request, "Revisa los campos marcados.")
    else:
        form = CotizacionForm(instance=cot)
        lineas = LineaFormSet(instance=cot, prefix="lin")

    return render(
        request,
        "core/cotizacion.html",
        {
            "proyecto": proyecto,
            "cot": cot,
            "form": form,
            "lineas": lineas,
            "seccion": "cotizaciones",
        },
    )


# ─── Etapa 3: avance ──────────────────────────────────────────────────────────


def avance(request, pk):
    proyecto = get_object_or_404(Proyecto.objects.select_related("cliente", "perfil"), pk=pk)
    if r := exigir_etapa(proyecto, Etapa.EJECUCION):
        return r

    fform = FechasProyectoForm(instance=proyecto, prefix="f")
    tform = TareaForm(prefix="t")
    rform = RegistroForm(prefix="r")

    if request.method == "POST":
        accion = request.POST.get("accion")
        if accion == "fechas":
            fform = FechasProyectoForm(request.POST, instance=proyecto, prefix="f")
            if fform.is_valid():
                fform.save()
                messages.success(request, "Fechas actualizadas.")
                return redirect("avance", pk)
        elif accion == "tarea":
            tform = TareaForm(request.POST, prefix="t")
            if tform.is_valid():
                tarea = tform.save(commit=False)
                tarea.proyecto = proyecto
                tarea.save()
                messages.success(request, "Tarea agregada.")
                return redirect("avance", pk)
        elif accion == "registro":
            rform = RegistroForm(request.POST, request.FILES, prefix="r")
            if rform.is_valid():
                with transaction.atomic():
                    reg = rform.save(commit=False)
                    reg.proyecto = proyecto
                    reg.save()
                    guardar_fotos(
                        proyecto,
                        rform.cleaned_data["fotos"],
                        Foto.Categoria.BITACORA,
                        registro=reg,
                    )
                messages.success(request, "Registro guardado en la bitácora.")
                return redirect("avance", pk)
        elif accion == "terminar":
            with transaction.atomic():
                cot = getattr(proyecto, "cotizacion", None)
                ReporteFinal.objects.get_or_create(
                    proyecto=proyecto,
                    defaults={
                        "fecha_entrega": date.today(),
                        "garantia": cot.garantia if cot else "",
                    },
                )
                proyecto.etapa = max(proyecto.etapa, Etapa.CIERRE)
                proyecto.save(update_fields=["etapa", "actualizado"])
            return redirect("reporte", pk)
        messages.error(request, "Revisa los campos marcados.")

    tareas = list(proyecto.tareas.prefetch_related("fotos"))
    semanas = max([4, *(t.semana_fin for t in tareas)])
    return render(
        request,
        "core/avance.html",
        {
            "proyecto": proyecto,
            "fform": fform,
            "tform": tform,
            "rform": rform,
            "tareas": tareas,
            "semanas": range(1, semanas + 1),
            "n_semanas": semanas,
            "registros": proyecto.registros.prefetch_related("fotos"),
            "transcurrido": proyecto.tiempo_transcurrido(),
            "seccion": "avance",
        },
    )


@require_POST
def tarea_toggle(request, pk, tarea_id):
    tarea = get_object_or_404(Tarea, pk=tarea_id, proyecto_id=pk)
    tarea.terminada = not tarea.terminada
    tarea.save(update_fields=["terminada"])
    return redirect(reverse("avance", args=[pk]) + "#cronograma")


@require_POST
def tarea_borrar(request, pk, tarea_id):
    get_object_or_404(Tarea, pk=tarea_id, proyecto_id=pk).delete()
    messages.success(request, "Tarea eliminada.")
    return redirect(reverse("avance", args=[pk]) + "#cronograma")


@require_POST
def tarea_fotos(request, pk, tarea_id):
    tarea = get_object_or_404(Tarea.objects.select_related("proyecto"), pk=tarea_id, proyecto_id=pk)
    try:
        archivos = FotosField().clean(request.FILES.getlist("fotos"))
    except ValidationError:
        messages.error(request, "Alguno de los archivos no es una imagen válida.")
        return redirect(reverse("avance", args=[pk]) + "#cronograma")
    n = guardar_fotos(tarea.proyecto, archivos, Foto.Categoria.TAREA, tarea=tarea)
    messages.success(request, f"{n} foto(s) agregada(s) a «{tarea.nombre}».")
    return redirect(reverse("avance", args=[pk]) + "#cronograma")


# ─── Etapa 4: reporte final ───────────────────────────────────────────────────


def reporte(request, pk):
    proyecto = get_object_or_404(Proyecto.objects.select_related("cliente", "perfil"), pk=pk)
    if r := exigir_etapa(proyecto, Etapa.CIERRE):
        return r
    rep = get_object_or_404(ReporteFinal, proyecto=proyecto)

    if request.method == "POST":
        form = ReporteForm(request.POST, request.FILES, instance=rep)
        if form.is_valid():
            with transaction.atomic():
                rep = form.save()
                guardar_fotos(proyecto, form.cleaned_data["fotos"], Foto.Categoria.ENTREGA)
                if "cerrar" in request.POST:
                    proyecto.etapa = Etapa.CERRADO
                    proyecto.save(update_fields=["etapa", "actualizado"])
            if "cerrar" in request.POST:
                messages.success(request, f"Proyecto {proyecto.codigo} cerrado.")
                if rep.publicar_blog:
                    ruta = blog.exportar(proyecto)
                    messages.info(
                        request,
                        f"Exportado al blog como «{ruta.name}». Reconstruye el blog para "
                        "publicarlo.",
                    )
                return redirect("tablero")
            messages.success(request, "Reporte guardado.")
            return redirect("reporte", pk)
        messages.error(request, "Revisa los campos marcados.")
    else:
        form = ReporteForm(instance=rep)

    return render(
        request,
        "core/reporte.html",
        {
            "proyecto": proyecto,
            "rep": rep,
            "form": form,
            "seccion": "reportes",
            **contexto_reporte(proyecto, rep),
        },
    )


def contexto_reporte(proyecto, rep):
    cot = getattr(proyecto, "cotizacion", None)
    filas = []
    for etiqueta, tipo, real in [
        ("Materiales", TipoLinea.MATERIAL, rep.real_materiales),
        ("Mano de obra", TipoLinea.MANO_OBRA, rep.real_mano_obra),
        ("Servicios", TipoLinea.SERVICIO, rep.real_servicios),
    ]:
        filas.append((etiqueta, cot.total_por_tipo(tipo) if cot else 0, real))
    return {
        "cot": cot,
        "presupuesto": filas,
        "cotizado_total": cot.subtotal if cot else 0,
        "antes": proyecto.fotos.filter(categoria=Foto.Categoria.VISITA),
        "despues": proyecto.fotos.filter(categoria=Foto.Categoria.ENTREGA),
    }


# ─── Fotos y archivos ─────────────────────────────────────────────────────────


@require_POST
def foto_borrar(request, foto_id):
    foto = get_object_or_404(Foto, pk=foto_id)
    foto.imagen.delete(save=False)
    foto.delete()
    messages.success(request, "Foto eliminada.")
    volver = request.POST.get("volver", "")
    if not url_has_allowed_host_and_scheme(volver, {request.get_host()}, request.is_secure()):
        volver = "tablero"
    return redirect(volver)


def media(request, ruta):
    """Sirve fotos, logos y firmas solo a usuarios con sesión iniciada."""
    try:
        archivo = Path(safe_join(settings.MEDIA_ROOT, ruta))
    except Exception as exc:  # noqa: BLE001 - ruta fuera de MEDIA_ROOT
        raise Http404 from exc
    if not archivo.is_file():
        raise Http404
    return FileResponse(archivo.open("rb"))


# ─── PDFs ─────────────────────────────────────────────────────────────────────


def visita_pdf(request, pk):
    proyecto = get_object_or_404(Proyecto, pk=pk)
    return pdf.respuesta(
        "core/pdf/visita.html",
        f"{proyecto.codigo}-visita.pdf",
        {
            "proyecto": proyecto,
            "visita": proyecto.visita,
            "fotos": proyecto.fotos.filter(categoria=Foto.Categoria.VISITA),
        },
    )


def cotizacion_pdf(request, pk):
    proyecto = get_object_or_404(Proyecto, pk=pk)
    cot = get_object_or_404(Cotizacion, proyecto=proyecto)
    return pdf.respuesta(
        "core/pdf/cotizacion.html", f"{cot.codigo}.pdf", {"proyecto": proyecto, "cot": cot}
    )


def avance_pdf(request, pk):
    proyecto = get_object_or_404(Proyecto, pk=pk)
    return pdf.respuesta(
        "core/pdf/avance.html",
        f"{proyecto.codigo}-avance.pdf",
        {
            "proyecto": proyecto,
            "tareas": proyecto.tareas.all(),
            "registros": proyecto.registros.all(),
            "transcurrido": proyecto.tiempo_transcurrido(),
        },
    )


def reporte_pdf(request, pk):
    proyecto = get_object_or_404(Proyecto, pk=pk)
    rep = get_object_or_404(ReporteFinal, proyecto=proyecto)
    return pdf.respuesta(
        "core/pdf/reporte.html",
        f"{proyecto.codigo}-reporte-final.pdf",
        {"proyecto": proyecto, "rep": rep, **contexto_reporte(proyecto, rep)},
    )


# ─── Clientes y perfiles ──────────────────────────────────────────────────────


def clientes(request):
    lista = Cliente.objects.annotate(n=Count("proyectos"))
    return render(request, "core/clientes.html", {"clientes": lista, "seccion": "clientes"})


def cliente_editar(request, pk=None):
    cliente = get_object_or_404(Cliente, pk=pk) if pk else None
    form = ClienteForm(request.POST or None, instance=cliente)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Cliente guardado.")
        return redirect("clientes")
    return render(
        request,
        "core/cliente_form.html",
        {
            "form": form,
            "cliente": cliente,
            "seccion": "clientes",
        },
    )


def perfiles(request, pk=None):
    lista = Perfil.objects.all()
    actual = get_object_or_404(Perfil, pk=pk) if pk else lista.first()
    if actual is None:
        return redirect("perfil_nuevo")
    return perfil_form(request, actual, lista)


def perfil_nuevo(request):
    return perfil_form(request, None, Perfil.objects.all())


def perfil_form(request, perfil, lista):
    form = PerfilForm(request.POST or None, request.FILES or None, instance=perfil)
    if request.method == "POST":
        if form.is_valid():
            nuevo = form.save(commit=False)
            dibujo = request.POST.get("firma_dibujada", "")
            if dibujo.startswith("data:image/png;base64,"):
                nuevo.firma.save("firma.png", png_desde_data_url(dibujo), save=False)
            if not Perfil.objects.exclude(pk=nuevo.pk).exists():
                nuevo.predeterminado = True
            nuevo.save()
            messages.success(request, "Perfil guardado.")
            return redirect("perfil", nuevo.pk)
        messages.error(request, "Revisa los campos marcados.")
    return render(
        request,
        "core/perfiles.html",
        {
            "form": form,
            "actual": perfil,
            "perfiles": lista,
            "seccion": "perfiles",
        },
    )
