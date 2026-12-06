from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import LoteForm, PredioForm, SectorForm
from .models import Predio, Sector
from .services import crear_lote, crear_predio, crear_sector


@login_required(login_url="/admin/login/")
@permission_required("predios.add_predio", raise_exception=True)
@require_http_methods(["GET", "POST"])
def crear_predio_view(request):
    form = PredioForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            crear_predio(request.user, **form.cleaned_data)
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


@login_required(login_url="/admin/login/")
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
            crear_sector(request.user, **form.cleaned_data)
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


@login_required(login_url="/admin/login/")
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

    form = LoteForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            crear_lote(request.user, **form.cleaned_data)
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
