from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from django.utils.http import url_has_allowed_host_and_scheme

import csv

from predios.models import Lote, Predio, Sector

from .forms import (
    CosechaRegistroForm,
    CultivoForm,
    SiembraRegistroForm,
    SiembrasActivasFilterForm,
    UnidadMedidaForm,
)
from .models import Cosecha, Cultivo, Siembra, UnidadMedida
from .services import (
    actualizar_cosecha,
    actualizar_cultivo,
    actualizar_siembra,
    actualizar_unidad_medida,
    confirmar_siembra,
    crear_cultivo,
    crear_unidad_medida,
    registrar_cosecha,
    registrar_siembra,
)


def _siembras_activas():
    return Siembra.objects.filter(cosecha__isnull=True).exclude(
        estado=Siembra.Estado.ANULADA
    )


def _celda_csv_segura(valor):
    """Neutraliza fórmulas de hoja de cálculo anteponiendo una comilla simple."""
    if isinstance(valor, str) and valor.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{valor}"
    return valor


@login_required
@permission_required("produccion.view_historial_productivo", raise_exception=True)
def historial_productivo_view(request):
    siembras = Siembra.objects.select_related(
        "lote__sector__predio",
        "cultivo",
        "unidad_medida",
        "usuario",
    )
    cosechas = Cosecha.objects.select_related(
        "siembra__lote__sector__predio",
        "siembra__cultivo",
        "unidad_medida",
        "usuario",
    )
    consulta = request.GET.get("q", "").strip()
    if consulta:
        siembras = siembras.filter(cultivo__nombre__icontains=consulta)
        cosechas = cosechas.filter(siembra__cultivo__nombre__icontains=consulta)
    return render(
        request,
        "produccion/historial.html",
        {
            "siembras": siembras,
            "cosechas": cosechas,
            "consulta": consulta,
        },
    )


@login_required
@permission_required("produccion.add_siembra", raise_exception=True)
def nueva_siembra_view(request):
    cantidad_siembras_activas = _siembras_activas().count()
    return render(
        request,
        "produccion/siembras.html",
        {"cantidad_siembras_activas": cantidad_siembras_activas},
    )


@login_required
@permission_required("produccion.view_siembra", raise_exception=True)
def siembras_activas_view(request):
    filter_form = SiembrasActivasFilterForm(request.GET)
    siembras = _siembras_activas().select_related(
        "lote__sector__predio",
        "cultivo",
        "unidad_medida",
        "usuario",
    )
    if filter_form.is_valid():
        filtros = filter_form.cleaned_data
        if filtros["predio"]:
            siembras = siembras.filter(
                lote__sector__predio=filtros["predio"],
            )
        if filtros["sector"]:
            siembras = siembras.filter(lote__sector=filtros["sector"])
        if filtros["cultivo"]:
            siembras = siembras.filter(cultivo=filtros["cultivo"])
        filtros_aplicados = any(filtros.values())
    else:
        filtros_aplicados = False

    filtros_enviados = any(
        request.GET.get(name)
        for name in ("predio", "sector", "cultivo")
    )
    return render(
        request,
        "produccion/siembras_activas.html",
        {
            "siembras": siembras,
            "filter_form": filter_form,
            "filtros_aplicados": filtros_aplicados,
            "filtros_enviados": filtros_enviados,
        },
    )


@login_required
@permission_required("predios.view_sector", raise_exception=True)
@require_http_methods(["GET"])
def sectores_por_predio_view(request):
    try:
        predio_id = int(request.GET["predio"])
    except (KeyError, ValueError):
        return JsonResponse({"error": "Selecciona un predio válido."}, status=400)

    predio = get_object_or_404(Predio.objects.only("pk"), pk=predio_id)
    sectores = Sector.objects.filter(
        predio=predio,
        is_active=True,
    ).order_by("nombre")
    return JsonResponse(
        {
            "results": [
                {"id": sector.pk, "nombre": sector.nombre}
                for sector in sectores
            ]
        }
    )


@login_required
@permission_required("predios.view_lote", raise_exception=True)
@require_http_methods(["GET"])
def lotes_por_sector_view(request):
    try:
        sector_id = int(request.GET["sector"])
    except (KeyError, ValueError):
        return JsonResponse({"error": "Selecciona un sector válido."}, status=400)

    sector = get_object_or_404(Sector.objects.only("pk"), pk=sector_id)
    lotes = Lote.objects.filter(
        sector=sector,
        sector__is_active=True,
        is_active=True,
    ).order_by("nombre")
    return JsonResponse(
        {
            "results": [
                {"id": lote.pk, "nombre": lote.nombre}
                for lote in lotes
            ]
        }
    )


@login_required
@permission_required("produccion.add_siembra", raise_exception=True)
@require_http_methods(["GET", "POST"])
def registrar_siembra_view(request):
    form = SiembraRegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            siembra = registrar_siembra(
                request.user,
                form.cleaned_data["lote"],
                form.cleaned_data["cultivo"],
                form.cleaned_data["unidad_medida"],
                form.cleaned_data["cantidad_sembrada"],
                form.cleaned_data["fecha_siembra"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            if siembra.estado == Siembra.Estado.CONFIRMADA:
                messages.success(
                    request,
                    "La siembra quedó confirmada y ya puede cosecharse.",
                )
            else:
                messages.success(
                    request,
                    "La siembra quedó pendiente de confirmación antes de cosechar.",
                )
            return redirect("produccion:nueva_siembra")
    return render(
        request,
        "produccion/formulario.html",
        {
            "form": form,
            "titulo": "Registrar siembra",
            "boton": "Registrar siembra",
            "siembra_summary": True,
        },
    )


@login_required
@permission_required("produccion.confirmar_siembra", raise_exception=True)
@require_http_methods(["POST"])
def confirmar_siembra_view(request, siembra_id):
    siembra = get_object_or_404(Siembra, pk=siembra_id)

    try:
        confirmar_siembra(request.user, siembra)
    except ValidationError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "La siembra fue confirmada correctamente.")

    siguiente = request.POST.get("next")
    if siguiente and url_has_allowed_host_and_scheme(
        siguiente,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(siguiente)

    return redirect("produccion:nueva_siembra")


@login_required
@permission_required("produccion.add_cosecha", raise_exception=True)
@require_http_methods(["GET", "POST"])
def registrar_cosecha_view(request):
    initial = {}
    if request.method == "GET" and request.GET.get("siembra"):
        initial["siembra"] = request.GET["siembra"]
    form = CosechaRegistroForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            registrar_cosecha(
                request.user,
                form.cleaned_data["siembra"],
                form.cleaned_data["unidad_medida"],
                form.cleaned_data["cantidad_cosechada"],
                form.cleaned_data["fecha_cosecha"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "La cosecha se registró correctamente.")
            return redirect("produccion:historial")
    return render(
        request,
        "produccion/formulario.html",
        {
            "form": form,
            "titulo": "Registrar cosecha",
            "boton": "Confirmar cosecha",
            "cosecha_summary": True,
        },
    )


@login_required
@permission_required("produccion.change_siembra", raise_exception=True)
@require_http_methods(["GET", "POST"])
def editar_siembra_view(request, siembra_id):
    siembra = get_object_or_404(Siembra, pk=siembra_id)
    form = SiembraRegistroForm(request.POST or None, instance=siembra)
    if request.method == "POST" and form.is_valid():
        try:
            actualizar_siembra(
                request.user,
                siembra,
                form.cleaned_data["lote"],
                form.cleaned_data["cultivo"],
                form.cleaned_data["unidad_medida"],
                form.cleaned_data["cantidad_sembrada"],
                form.cleaned_data["fecha_siembra"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "La siembra se actualizó correctamente.")
            return redirect("produccion:historial")
    return render(
        request,
        "produccion/formulario.html",
        {"form": form, "titulo": "Editar siembra", "boton": "Guardar cambios"},
    )


@login_required
@permission_required("produccion.change_cosecha", raise_exception=True)
@require_http_methods(["GET", "POST"])
def editar_cosecha_view(request, cosecha_id):
    cosecha = get_object_or_404(Cosecha, pk=cosecha_id)
    form = CosechaRegistroForm(request.POST or None, instance=cosecha)
    if request.method == "POST" and form.is_valid():
        try:
            actualizar_cosecha(
                request.user,
                cosecha,
                form.cleaned_data["siembra"],
                form.cleaned_data["unidad_medida"],
                form.cleaned_data["cantidad_cosechada"],
                form.cleaned_data["fecha_cosecha"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "La cosecha se actualizó correctamente.")
            return redirect("produccion:historial")
    return render(
        request,
        "produccion/formulario.html",
        {"form": form, "titulo": "Editar cosecha", "boton": "Guardar cambios"},
    )


@login_required
@permission_required("produccion.view_siembra", raise_exception=True)
def detalle_siembra_view(request, siembra_id):
    siembra = get_object_or_404(
        Siembra.objects.select_related(
            "lote__sector__predio",
            "cultivo",
            "unidad_medida",
            "usuario",
        ).prefetch_related("cosecha"),
        pk=siembra_id,
    )
    return render(request, "produccion/detalle_siembra.html", {"siembra": siembra})


@login_required
@permission_required("produccion.view_cultivo", raise_exception=True)
@require_http_methods(["GET", "POST"])
def gestionar_cultivos_view(request):
    form = CultivoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            crear_cultivo(request.user, form.cleaned_data["nombre"])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El cultivo fue creado.")
            return redirect("produccion:cultivos")
    return render(
        request,
        "produccion/catalogos.html",
        {
            "form": form,
            "titulo": "Cultivos",
            "objetos": Cultivo.objects.all(),
            "tipo": "cultivo",
        },
    )


@login_required
@permission_required("produccion.view_unidadmedida", raise_exception=True)
@require_http_methods(["GET", "POST"])
def gestionar_unidades_view(request):
    form = UnidadMedidaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            crear_unidad_medida(request.user, form.cleaned_data["nombre"])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "La unidad de medida fue creada.")
            return redirect("produccion:unidades")
    return render(
        request,
        "produccion/catalogos.html",
        {
            "form": form,
            "titulo": "Unidades de medida",
            "objetos": UnidadMedida.objects.all(),
            "tipo": "unidad",
        },
    )


@login_required
@permission_required("produccion.change_cultivo", raise_exception=True)
@require_http_methods(["GET", "POST"])
def editar_cultivo_view(request, cultivo_id):
    cultivo = get_object_or_404(Cultivo, pk=cultivo_id)
    form = CultivoForm(request.POST or None, instance=cultivo)
    if request.method == "POST" and form.is_valid():
        try:
            actualizar_cultivo(request.user, cultivo, form.cleaned_data["nombre"])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El cultivo fue actualizado.")
            return redirect("produccion:cultivos")
    return render(
        request,
        "produccion/formulario.html",
        {"form": form, "titulo": "Editar cultivo", "boton": "Guardar cambios"},
    )


@login_required
@permission_required("produccion.change_unidadmedida", raise_exception=True)
@require_http_methods(["GET", "POST"])
def editar_unidad_view(request, unidad_id):
    unidad = get_object_or_404(UnidadMedida, pk=unidad_id)
    form = UnidadMedidaForm(request.POST or None, instance=unidad)
    if request.method == "POST" and form.is_valid():
        try:
            actualizar_unidad_medida(request.user, unidad, form.cleaned_data["nombre"])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "La unidad fue actualizada.")
            return redirect("produccion:unidades")
    return render(
        request,
        "produccion/formulario.html",
        {"form": form, "titulo": "Editar unidad de medida", "boton": "Guardar cambios"},
    )


@login_required
@permission_required("produccion.exportar_reporte_productividad", raise_exception=True)
def exportar_productividad_view(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="productividad.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["Fecha", "Tipo", "Cultivo", "Lote", "Cantidad", "Unidad"])
    for siembra in Siembra.objects.select_related(
        "cultivo", "lote", "unidad_medida"
    ):
        writer.writerow([
            siembra.fecha_siembra,
            "Siembra",
            _celda_csv_segura(siembra.cultivo.nombre),
            _celda_csv_segura(siembra.lote.nombre),
            siembra.cantidad_sembrada,
            _celda_csv_segura(siembra.unidad_medida.nombre),
        ])
    for cosecha in Cosecha.objects.select_related(
        "siembra__cultivo", "siembra__lote", "unidad_medida"
    ):
        writer.writerow([
            cosecha.fecha_cosecha,
            "Cosecha",
            _celda_csv_segura(cosecha.siembra.cultivo.nombre),
            _celda_csv_segura(cosecha.siembra.lote.nombre),
            cosecha.cantidad_cosechada,
            _celda_csv_segura(cosecha.unidad_medida.nombre),
        ])
    return response
