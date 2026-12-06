from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

import csv

from .forms import (
    CosechaRegistroForm,
    CultivoForm,
    SiembraRegistroForm,
    UnidadMedidaForm,
)
from .models import Cosecha, Cultivo, Siembra, UnidadMedida
from .services import (
    actualizar_cosecha,
    actualizar_cultivo,
    actualizar_siembra,
    actualizar_unidad_medida,
    crear_cultivo,
    crear_unidad_medida,
    registrar_cosecha,
    registrar_siembra,
)


@login_required(login_url="/admin/login/")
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


@login_required(login_url="/admin/login/")
@permission_required("produccion.add_siembra", raise_exception=True)
@require_http_methods(["GET", "POST"])
def registrar_siembra_view(request):
    form = SiembraRegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            registrar_siembra(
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
            messages.success(request, "La siembra se registró correctamente.")
            return redirect("produccion:historial")
    return render(
        request,
        "produccion/formulario.html",
        {"form": form, "titulo": "Registrar siembra", "boton": "Registrar siembra"},
    )


@login_required(login_url="/admin/login/")
@permission_required("produccion.add_cosecha", raise_exception=True)
@require_http_methods(["GET", "POST"])
def registrar_cosecha_view(request):
    form = CosechaRegistroForm(request.POST or None)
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
        {"form": form, "titulo": "Registrar cosecha", "boton": "Registrar cosecha"},
    )


@login_required(login_url="/admin/login/")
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


@login_required(login_url="/admin/login/")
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


@login_required(login_url="/admin/login/")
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


@login_required(login_url="/admin/login/")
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


@login_required(login_url="/admin/login/")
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


@login_required(login_url="/admin/login/")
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


@login_required(login_url="/admin/login/")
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


@login_required(login_url="/admin/login/")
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
            siembra.cultivo.nombre,
            siembra.lote.nombre,
            siembra.cantidad_sembrada,
            siembra.unidad_medida.nombre,
        ])
    for cosecha in Cosecha.objects.select_related(
        "siembra__cultivo", "siembra__lote", "unidad_medida"
    ):
        writer.writerow([
            cosecha.fecha_cosecha,
            "Cosecha",
            cosecha.siembra.cultivo.nombre,
            cosecha.siembra.lote.nombre,
            cosecha.cantidad_cosechada,
            cosecha.unidad_medida.nombre,
        ])
    return response
