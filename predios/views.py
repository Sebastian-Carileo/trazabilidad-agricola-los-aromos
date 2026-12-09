from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from auditoria.models import Auditoria
from produccion.models import Cosecha, Siembra

from .forms import LoteCreationForm, LoteForm, PredioForm, SectorForm
from .models import Lote, Predio, Sector
from .services import (
    actualizar_lote,
    actualizar_predio,
    actualizar_sector,
    crear_lote,
    crear_predio,
    crear_sector,
)


@login_required
def dashboard_view(request):
    actividad_reciente = []
    if request.user.has_perm("auditoria.view_auditoria"):
        actividad_reciente = Auditoria.objects.select_related("usuario")[:5]

    return render(
        request,
        "predios/dashboard.html",
        {
            "total_predios": Predio.objects.count(),
            "total_sectores": Sector.objects.count(),
            "total_lotes": Lote.objects.count(),
            "total_registros": Siembra.objects.count() + Cosecha.objects.count(),
            "actividad_reciente": actividad_reciente,
        },
    )


@login_required
@permission_required("predios.view_predio", raise_exception=True)
def lista_predios_view(request):
    consulta = request.GET.get("q", "").strip()
    predios = Predio.objects.prefetch_related("sector_set__lote_set")
    if consulta:
        predios = predios.filter(nombre__icontains=consulta)
    return render(
        request,
        "predios/lista.html",
        {"predios": predios, "consulta": consulta},
    )


@login_required
@permission_required("predios.add_predio", raise_exception=True)
@require_http_methods(["GET", "POST"])
def crear_predio_view(request):
    form = PredioForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            crear_predio(
                request.user,
                form.cleaned_data["nombre"],
                form.cleaned_data["superficie_total"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El predio se creó correctamente.")
            return redirect("predios:nuevo_predio")

    return render(
        request,
        "predios/formulario.html",
        {"form": form, "titulo": "Crear predio", "boton": "Crear predio"},
    )


@login_required
@permission_required("predios.add_sector", raise_exception=True)
@require_http_methods(["GET", "POST"])
def crear_sector_view(request):
    if not Predio.objects.exists():
        return render(
            request,
            "predios/requisito_faltante.html",
            {
                "entidad": "un sector",
                "requisito": "un predio",
                "url_creacion": (
                    "predios:nuevo_predio"
                    if request.user.has_perm("predios.add_predio")
                    else None
                ),
                "texto_enlace": "Crear predio",
            },
        )

    form = SectorForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            crear_sector(
                request.user,
                form.cleaned_data["predio"],
                form.cleaned_data["nombre"],
                form.cleaned_data["superficie"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El sector se creó correctamente.")
            return redirect("predios:nuevo_sector")

    return render(
        request,
        "predios/formulario.html",
        {"form": form, "titulo": "Crear sector", "boton": "Crear sector"},
    )


@login_required
@permission_required("predios.add_lote", raise_exception=True)
@require_http_methods(["GET", "POST"])
def crear_lote_view(request):
    if not Sector.objects.exists():
        hay_predios = Predio.objects.exists()
        requisito = "un sector" if hay_predios else "un predio y un sector"
        if hay_predios:
            puede_crear_requisito = request.user.has_perm("predios.add_sector")
            url_creacion = "predios:nuevo_sector"
            texto_enlace = "Crear sector"
        else:
            puede_crear_requisito = request.user.has_perm("predios.add_predio")
            url_creacion = "predios:nuevo_predio"
            texto_enlace = "Crear predio"

        return render(
            request,
            "predios/requisito_faltante.html",
            {
                "entidad": "un lote",
                "requisito": requisito,
                "url_creacion": url_creacion if puede_crear_requisito else None,
                "texto_enlace": texto_enlace,
            },
        )

    form = LoteCreationForm(
        request.POST if request.method == "POST" else None,
        initial={"predio": request.GET.get("predio")},
    )
    if request.method == "POST" and form.is_valid():
        try:
            crear_lote(
                request.user,
                form.cleaned_data["sector"],
                form.cleaned_data["nombre"],
                form.cleaned_data["superficie"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El lote se creó correctamente.")
            return redirect("predios:nuevo_lote")

    return render(
        request,
        "predios/formulario.html",
        {"form": form, "titulo": "Crear lote", "boton": "Crear lote"},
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
    sectores = (
        Sector.objects.filter(predio=predio, is_active=True)
        .annotate(superficie_ocupada=Sum("lote__superficie"))
        .order_by("nombre")
    )
    results = []
    for sector in sectores:
        disponible = max(
            sector.superficie - (sector.superficie_ocupada or Decimal("0.00")),
            Decimal("0.00"),
        )
        results.append(
            {
                "id": sector.pk,
                "nombre": sector.nombre,
                "disponible": f"{disponible:.2f}",
            }
        )

    return JsonResponse({"results": results})


@login_required
@permission_required("predios.change_predio", raise_exception=True)
@require_http_methods(["GET", "POST"])
def editar_predio_view(request, predio_id):
    predio = get_object_or_404(Predio, pk=predio_id)
    form = PredioForm(request.POST or None, instance=predio)
    if request.method == "POST" and form.is_valid():
        try:
            actualizar_predio(
                request.user,
                predio,
                form.cleaned_data["nombre"],
                form.cleaned_data["superficie_total"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El predio se actualizó correctamente.")
            return redirect("predios:lista_predios")
    return render(
        request,
        "predios/formulario.html",
        {"form": form, "titulo": "Editar predio", "boton": "Guardar cambios"},
    )


@login_required
@permission_required("predios.change_sector", raise_exception=True)
@require_http_methods(["GET", "POST"])
def editar_sector_view(request, sector_id):
    sector = get_object_or_404(Sector, pk=sector_id)
    form = SectorForm(request.POST or None, instance=sector)
    if request.method == "POST" and form.is_valid():
        try:
            actualizar_sector(
                request.user,
                sector,
                form.cleaned_data["predio"],
                form.cleaned_data["nombre"],
                form.cleaned_data["superficie"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El sector se actualizó correctamente.")
            return redirect("predios:lista_predios")
    return render(
        request,
        "predios/formulario.html",
        {"form": form, "titulo": "Editar sector", "boton": "Guardar cambios"},
    )


@login_required
@permission_required("predios.change_lote", raise_exception=True)
@require_http_methods(["GET", "POST"])
def editar_lote_view(request, lote_id):
    lote = get_object_or_404(Lote, pk=lote_id)
    form = LoteForm(request.POST or None, instance=lote)
    if request.method == "POST" and form.is_valid():
        try:
            actualizar_lote(
                request.user,
                lote,
                form.cleaned_data["sector"],
                form.cleaned_data["nombre"],
                form.cleaned_data["superficie"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El lote se actualizó correctamente.")
            return redirect("predios:lista_predios")
    return render(
        request,
        "predios/formulario.html",
        {"form": form, "titulo": "Editar lote", "boton": "Guardar cambios"},
    )
