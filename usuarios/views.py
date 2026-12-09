from django.db.models import F, Q, Value
from django.db.models.functions import Replace
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import (
    AsignarRolForm,
    CambiarContrasenaForm,
    ReasignarRolForm,
    UsuarioActualizarForm,
    UsuarioCrearForm,
)
from .models import Usuario
from .services import (
    activar_usuario,
    actualizar_usuario,
    asignar_rol,
    cambiar_contrasena,
    crear_usuario,
    desactivar_usuario,
    eliminar_usuario,
    quitar_rol,
    reasignar_rol,
)
from .rbac import ROLE_PERMISSIONS
from .validators import compactar_rut, normalizar_rut


def _usuarios_de_negocio():
    # Los superusuarios son cuentas técnicas del admin de Django.
    return Usuario.objects.filter(is_superuser=False)


def _rol_negocio(usuario):
    return next(
        (
            grupo
            for grupo in usuario.groups.all()
            if grupo.name in ROLE_PERMISSIONS
        ),
        None,
    )


@login_required
@permission_required("usuarios.view_usuario", raise_exception=True)
def lista_usuarios_view(request):
    base = _usuarios_de_negocio()
    usuarios = base.prefetch_related("groups")
    total_usuarios = base.count()
    total_activos = base.filter(is_active=True).count()
    consulta_original = request.GET.get("q", "").strip()
    consulta = consulta_original
    if consulta_original:
        try:
            consulta = normalizar_rut(consulta_original)
        except ValidationError:
            pass

        rut_compacto = compactar_rut(consulta)
        if rut_compacto:
            usuarios = usuarios.annotate(
                rut_compacto=Replace(
                    Replace(F("rut"), Value("."), Value("")),
                    Value("-"),
                    Value(""),
                )
            ).filter(
                Q(username__icontains=consulta_original)
                | Q(rut_compacto__icontains=rut_compacto)
            )
        else:
            usuarios = usuarios.filter(username__icontains=consulta_original)
    usuarios = list(usuarios.distinct())
    for usuario in usuarios:
        usuario.rol_negocio = _rol_negocio(usuario)
    return render(
        request,
        "usuarios/lista.html",
        {
            "usuarios": usuarios,
            "consulta": consulta,
            "total_usuarios": total_usuarios,
            "total_administradores": base.filter(
                groups__name="Administrador"
            ).distinct().count(),
            "total_operarios": base.filter(
                groups__name="Operario"
            ).distinct().count(),
            "porcentaje_activos": round(total_activos * 100 / total_usuarios)
            if total_usuarios
            else 0,
        },
    )


@login_required
@permission_required("usuarios.view_usuario", raise_exception=True)
def detalle_usuario_view(request, usuario_id):
    usuario = get_object_or_404(
        _usuarios_de_negocio().prefetch_related("groups"),
        pk=usuario_id,
    )
    usuario.rol_negocio = _rol_negocio(usuario)
    return render(request, "usuarios/detalle.html", {"usuario": usuario})


@login_required
@permission_required("usuarios.add_usuario", raise_exception=True)
@permission_required("usuarios.asignar_rol", raise_exception=True)
@require_http_methods(["GET", "POST"])
def crear_usuario_view(request):
    form = UsuarioCrearForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            crear_usuario(
                request.user,
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password"],
                rut=form.cleaned_data["rut"],
                first_name=form.cleaned_data["first_name"],
                last_name=form.cleaned_data["last_name"],
                email=form.cleaned_data["email"],
                nombre_rol=form.cleaned_data["nombre_rol"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El usuario se creó correctamente.")
            return redirect("usuarios:lista")
    return render(
        request,
        "usuarios/formulario.html",
        {"form": form, "titulo": "Crear usuario", "boton": "Crear usuario"},
    )


@login_required
@permission_required("usuarios.change_usuario", raise_exception=True)
@require_http_methods(["GET", "POST"])
def actualizar_usuario_view(request, usuario_id):
    usuario = get_object_or_404(_usuarios_de_negocio(), pk=usuario_id)
    form = UsuarioActualizarForm(request.POST or None, instance=usuario)
    if request.method == "POST" and form.is_valid():
        try:
            actualizar_usuario(
                request.user,
                usuario,
                username=form.cleaned_data["username"],
                rut=form.cleaned_data["rut"],
                first_name=form.cleaned_data["first_name"],
                last_name=form.cleaned_data["last_name"],
                email=form.cleaned_data["email"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El usuario se actualizó correctamente.")
            return redirect("usuarios:lista")
    return render(
        request,
        "usuarios/formulario.html",
        {"form": form, "titulo": "Editar usuario", "boton": "Guardar cambios"},
    )


@login_required
@permission_required("usuarios.change_usuario", raise_exception=True)
@require_http_methods(["GET", "POST"])
def cambiar_contrasena_view(request, usuario_id):
    usuario = get_object_or_404(_usuarios_de_negocio(), pk=usuario_id)
    form = CambiarContrasenaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            cambiar_contrasena(
                request.user,
                usuario,
                form.cleaned_data["contrasena_nueva"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "La contraseña se actualizó correctamente.")
            return redirect("usuarios:lista")
    return render(
        request,
        "usuarios/formulario.html",
        {"form": form, "titulo": "Cambiar contraseña", "boton": "Cambiar contraseña"},
    )


@login_required
@permission_required("usuarios.desactivar_usuario", raise_exception=True)
@require_http_methods(["POST"])
def desactivar_usuario_view(request, usuario_id):
    usuario = get_object_or_404(_usuarios_de_negocio(), pk=usuario_id)
    try:
        desactivar_usuario(request.user, usuario)
    except ValidationError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "El usuario fue desactivado.")
    return redirect("usuarios:lista")


@login_required
@permission_required("usuarios.delete_usuario", raise_exception=True)
@require_http_methods(["POST"])
def eliminar_usuario_view(request, usuario_id):
    usuario = get_object_or_404(_usuarios_de_negocio(), pk=usuario_id)
    try:
        eliminar_usuario(request.user, usuario)
    except ValidationError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "El usuario fue eliminado permanentemente.")
    return redirect("usuarios:lista")


@login_required
@permission_required("usuarios.activar_usuario", raise_exception=True)
@require_http_methods(["POST"])
def activar_usuario_view(request, usuario_id):
    usuario = get_object_or_404(_usuarios_de_negocio(), pk=usuario_id)
    try:
        activar_usuario(request.user, usuario)
    except ValidationError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "El usuario fue activado.")
    return redirect("usuarios:lista")


@login_required
@permission_required("usuarios.asignar_rol", raise_exception=True)
@require_http_methods(["GET", "POST"])
def asignar_rol_view(request, usuario_id):
    usuario = get_object_or_404(_usuarios_de_negocio(), pk=usuario_id)
    if _rol_negocio(usuario):
        messages.info(request, "El usuario ya tiene un rol; usa Reasignar rol.")
        return redirect("usuarios:reasignar_rol", usuario_id=usuario.pk)

    form = AsignarRolForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            asignar_rol(request.user, usuario, form.cleaned_data["nombre_rol"])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El rol fue asignado correctamente.")
            return redirect("usuarios:lista")
    return render(
        request,
        "usuarios/formulario.html",
        {"form": form, "titulo": "Asignar rol", "boton": "Asignar rol"},
    )


@login_required
@permission_required("usuarios.asignar_rol", raise_exception=True)
@require_http_methods(["GET", "POST"])
def reasignar_rol_view(request, usuario_id):
    usuario = get_object_or_404(
        _usuarios_de_negocio().prefetch_related("groups"),
        pk=usuario_id,
    )
    roles_actuales = [
        grupo
        for grupo in usuario.groups.all()
        if grupo.name in ROLE_PERMISSIONS
    ]
    if len(roles_actuales) != 1:
        messages.error(
            request,
            "Solo se puede reasignar el rol de un usuario con exactamente uno.",
        )
        return redirect("usuarios:lista")

    rol_actual = roles_actuales[0]
    form = ReasignarRolForm(request.POST or None, actor=request.user)
    form.fields["nombre_rol"].choices = [
        (nombre, nombre)
        for nombre in ROLE_PERMISSIONS
        if nombre != rol_actual.name
    ]
    if request.method == "POST" and form.is_valid():
        try:
            reasignar_rol(
                request.user,
                usuario,
                form.cleaned_data["nombre_rol"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "El rol fue reasignado correctamente.")
            return redirect("usuarios:lista")
    return render(
        request,
        "usuarios/formulario.html",
        {
            "form": form,
            "titulo": "Reasignar rol",
            "boton": "Reasignar rol",
        },
    )


@login_required
@permission_required("usuarios.quitar_rol", raise_exception=True)
@require_http_methods(["POST"])
def quitar_rol_view(request, usuario_id):
    usuario = get_object_or_404(_usuarios_de_negocio(), pk=usuario_id)
    nombre_rol = request.POST.get("nombre_rol", "").strip()
    try:
        quitar_rol(request.user, usuario, nombre_rol)
    except ValidationError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "El rol fue quitado correctamente.")
    return redirect("usuarios:lista")
