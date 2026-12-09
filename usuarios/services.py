from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models.deletion import ProtectedError

from .permissions import require_permission
from .rbac import ROLE_PERMISSIONS
from auditoria.constants import (
    ACCION_ASIGNAR_ROL,
    ACCION_ACTIVAR,
    ACCION_CREAR,
    ACCION_DESACTIVAR,
    ACCION_ELIMINAR,
    ACCION_EDITAR,
    ACCION_QUITAR_ROL,
    OBJETO_USUARIO,
)
from auditoria.services import registrar_auditoria, registrar_edicion

from .models import Usuario


def _etiqueta_usuario(usuario):
    return usuario.get_username()


def crear_usuario(
    actor,
    *,
    username,
    password,
    rut,
    first_name="",
    last_name="",
    email="",
    nombre_rol=None,
):
    require_permission(actor, "usuarios.add_usuario")

    usuario = Usuario(
        username=username,
        rut=rut,
        first_name=first_name,
        last_name=last_name,
        email=email,
    )
    usuario.full_clean(exclude=["password"])
    validate_password(password, usuario)
    with transaction.atomic():
        usuario = Usuario.objects.create_user(
            username=username,
            password=password,
            rut=usuario.rut,
            first_name=usuario.first_name,
            last_name=usuario.last_name,
            email=email,
        )

        registrar_auditoria(
            usuario=actor,
            accion=ACCION_CREAR,
            tipo_objeto=OBJETO_USUARIO,
            objeto_afectado=_etiqueta_usuario(usuario),
            objeto_id=usuario.pk,
            valor_nuevo=f"Usuario creado: {_etiqueta_usuario(usuario)}",
        )

        if nombre_rol is not None:
            asignar_rol(actor, usuario, nombre_rol)

    return usuario


def actualizar_usuario(
    actor,
    usuario,
    *,
    username,
    rut,
    first_name,
    last_name,
    email,
):
    require_permission(actor, "usuarios.change_usuario")

    valores_anteriores = {
        "username": usuario.username,
        "rut": usuario.rut,
        "first_name": usuario.first_name,
        "last_name": usuario.last_name,
        "email": usuario.email,
    }

    usuario.username = username
    usuario.rut = rut
    usuario.first_name = first_name
    usuario.last_name = last_name
    usuario.email = email
    usuario.full_clean()
    cambios = {
        "username": (valores_anteriores["username"], usuario.username),
        "rut": (valores_anteriores["rut"], usuario.rut),
        "first_name": (valores_anteriores["first_name"], usuario.first_name),
        "last_name": (valores_anteriores["last_name"], usuario.last_name),
        "email": (valores_anteriores["email"], usuario.email),
    }
    usuario.save()

    registrar_edicion(
        usuario=actor,
        tipo_objeto=OBJETO_USUARIO,
        objeto_afectado=_etiqueta_usuario(usuario),
        objeto_id=usuario.pk,
        cambios=cambios,
    )

    return usuario


def cambiar_contrasena(actor, usuario, contrasena_nueva):
    require_permission(actor, "usuarios.change_usuario")

    validate_password(contrasena_nueva, usuario)
    usuario.set_password(contrasena_nueva)
    usuario.save(update_fields=["password"])

    registrar_auditoria(
        usuario=actor,
        accion=ACCION_EDITAR,
        tipo_objeto=OBJETO_USUARIO,
        objeto_afectado=_etiqueta_usuario(usuario),
        objeto_id=usuario.pk,
        valor_nuevo="Contraseña actualizada; el secreto no se almacena",
    )

    return usuario


def desactivar_usuario(actor, usuario):
    require_permission(actor, "usuarios.desactivar_usuario")

    if not usuario.is_active:
        raise ValidationError("El usuario ya está desactivado.")

    usuario.is_active = False
    usuario.save(update_fields=["is_active"])

    registrar_auditoria(
        usuario=actor,
        accion=ACCION_DESACTIVAR,
        tipo_objeto=OBJETO_USUARIO,
        objeto_afectado=_etiqueta_usuario(usuario),
        objeto_id=usuario.pk,
        valor_anterior="Activo",
        valor_nuevo="Inactivo",
    )

    return usuario


def eliminar_usuario(actor, usuario):
    require_permission(actor, "usuarios.delete_usuario")

    if actor.pk == usuario.pk:
        raise ValidationError("No puedes eliminar tu propia cuenta.")

    usuario_id = usuario.pk
    etiqueta_usuario = _etiqueta_usuario(usuario)
    with transaction.atomic():
        try:
            usuario.delete()
        except ProtectedError as error:
            raise ValidationError(
                "No se puede eliminar este usuario porque tiene registros "
                "de auditoría o de producción. Puedes desactivarlo en su lugar."
            ) from error

        registrar_auditoria(
            usuario=actor,
            accion=ACCION_ELIMINAR,
            tipo_objeto=OBJETO_USUARIO,
            objeto_afectado=etiqueta_usuario,
            objeto_id=usuario_id,
            valor_anterior=f"Usuario eliminado: {etiqueta_usuario}",
        )

    return usuario


def activar_usuario(actor, usuario):
    require_permission(actor, "usuarios.activar_usuario")

    if usuario.is_active:
        raise ValidationError("El usuario ya está activo.")

    usuario.is_active = True
    usuario.save(update_fields=["is_active"])

    registrar_auditoria(
        usuario=actor,
        accion=ACCION_ACTIVAR,
        tipo_objeto=OBJETO_USUARIO,
        objeto_afectado=_etiqueta_usuario(usuario),
        objeto_id=usuario.pk,
        valor_anterior="Inactivo",
        valor_nuevo="Activo",
    )

    return usuario


def asignar_rol(actor, usuario, nombre_rol):
    require_permission(actor, "usuarios.asignar_rol")
    if nombre_rol not in ROLE_PERMISSIONS:
        raise ValidationError(f"El rol {nombre_rol} no es válido.")

    grupo = Group.objects.get(name=nombre_rol)

    if usuario.groups.filter(pk=grupo.pk).exists():
        raise ValidationError(f"El usuario ya tiene el rol {nombre_rol}.")

    roles_actuales = usuario.groups.filter(name__in=ROLE_PERMISSIONS)
    if roles_actuales.exists():
        nombre_rol_actual = roles_actuales.values_list("name", flat=True).first()
        raise ValidationError(
            f"El usuario ya tiene el rol {nombre_rol_actual}; "
            "debe quitarlo antes de asignar otro."
        )

    roles_anteriores = sorted(usuario.groups.values_list("name", flat=True))
    usuario.groups.add(grupo)
    roles_nuevos = sorted(usuario.groups.values_list("name", flat=True))

    registrar_auditoria(
        usuario=actor,
        accion=ACCION_ASIGNAR_ROL,
        tipo_objeto=OBJETO_USUARIO,
        objeto_afectado=_etiqueta_usuario(usuario),
        objeto_id=usuario.pk,
        valor_anterior=", ".join(roles_anteriores) or "(sin roles)",
        valor_nuevo=", ".join(roles_nuevos),
    )

    return usuario


def reasignar_rol(actor, usuario, nombre_rol):
    require_permission(actor, "usuarios.asignar_rol")
    if nombre_rol not in ROLE_PERMISSIONS:
        raise ValidationError(f"El rol {nombre_rol} no es válido.")

    roles_actuales = list(
        usuario.groups.filter(name__in=ROLE_PERMISSIONS).order_by("name")
    )
    if len(roles_actuales) != 1:
        raise ValidationError(
            "Solo se puede reasignar el rol de un usuario que tenga exactamente uno."
        )

    rol_actual = roles_actuales[0]
    if rol_actual.name == nombre_rol:
        raise ValidationError("El usuario ya tiene ese rol asignado.")

    nuevo_grupo = Group.objects.get(name=nombre_rol)
    roles_anteriores = sorted(usuario.groups.values_list("name", flat=True))
    with transaction.atomic():
        usuario.groups.remove(rol_actual)
        usuario.groups.add(nuevo_grupo)
        roles_nuevos = sorted(usuario.groups.values_list("name", flat=True))

        registrar_auditoria(
            usuario=actor,
            accion=ACCION_ASIGNAR_ROL,
            tipo_objeto=OBJETO_USUARIO,
            objeto_afectado=_etiqueta_usuario(usuario),
            objeto_id=usuario.pk,
            valor_anterior=", ".join(roles_anteriores) or "(sin roles)",
            valor_nuevo=", ".join(roles_nuevos),
        )

    for atributo in ("_perm_cache", "_user_perm_cache", "_group_perm_cache"):
        usuario.__dict__.pop(atributo, None)

    return usuario


def quitar_rol(actor, usuario, nombre_rol):
    require_permission(actor, "usuarios.quitar_rol")
    if nombre_rol not in ROLE_PERMISSIONS:
        raise ValidationError(f"El rol {nombre_rol} no es válido.")

    grupo = Group.objects.get(name=nombre_rol)

    if not usuario.groups.filter(pk=grupo.pk).exists():
        raise ValidationError(f"El usuario no tiene el rol {nombre_rol}.")

    roles_anteriores = sorted(usuario.groups.values_list("name", flat=True))
    usuario.groups.remove(grupo)
    roles_nuevos = sorted(usuario.groups.values_list("name", flat=True))

    registrar_auditoria(
        usuario=actor,
        accion=ACCION_QUITAR_ROL,
        tipo_objeto=OBJETO_USUARIO,
        objeto_afectado=_etiqueta_usuario(usuario),
        objeto_id=usuario.pk,
        valor_anterior=", ".join(roles_anteriores),
        valor_nuevo=", ".join(roles_nuevos) or "(sin roles)",
    )

    return usuario
