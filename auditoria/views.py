from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import get_object_or_404, render

from .models import Auditoria


@login_required(login_url="/admin/login/")
@permission_required("auditoria.view_auditoria", raise_exception=True)
def lista_auditoria_view(request):
    auditorias = Auditoria.objects.select_related("usuario")

    consulta = request.GET.get("q", "").strip()
    accion = request.GET.get("accion", "").strip()
    tipo_objeto = request.GET.get("tipo_objeto", "").strip()
    usuario = request.GET.get("usuario", "").strip()

    if consulta:
        auditorias = auditorias.filter(objeto_afectado__icontains=consulta)
    if accion:
        auditorias = auditorias.filter(accion=accion)
    if tipo_objeto:
        auditorias = auditorias.filter(tipo_objeto=tipo_objeto)
    if usuario:
        auditorias = auditorias.filter(
            usuario__username__icontains=usuario
        )

    return render(
        request,
        "auditoria/lista.html",
        {
            "auditorias": auditorias,
            "consulta": consulta,
            "accion_seleccionada": accion,
            "tipo_seleccionado": tipo_objeto,
            "usuario_filtro": usuario,
            "acciones": Auditoria._meta.get_field("accion").choices,
            "tipos_objeto": Auditoria._meta.get_field("tipo_objeto").choices,
        },
    )


@login_required(login_url="/admin/login/")
@permission_required("auditoria.view_auditoria", raise_exception=True)
def detalle_auditoria_view(request, auditoria_id):
    evento = get_object_or_404(
        Auditoria.objects.select_related("usuario"),
        pk=auditoria_id,
    )
    return render(request, "auditoria/detalle.html", {"evento": evento})


consultar_auditoria_view = lista_auditoria_view
