from django.apps import apps
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db.models.signals import m2m_changed, post_migrate


ROLE_PERMISSIONS = {
    "Administrador": (
        "usuarios.add_usuario",
        "usuarios.view_usuario",
        "usuarios.change_usuario",
        "usuarios.desactivar_usuario",
        "usuarios.activar_usuario",
        "usuarios.asignar_rol",
        "usuarios.quitar_rol",
        "predios.add_predio",
        "predios.view_predio",
        "predios.change_predio",
        "predios.desactivar_predio",
        "predios.activar_predio",
        "predios.add_sector",
        "predios.view_sector",
        "predios.change_sector",
        "predios.delete_sector",
        "predios.desactivar_sector",
        "predios.activar_sector",
        "predios.add_lote",
        "predios.view_lote",
        "predios.change_lote",
        "predios.delete_lote",
        "predios.desactivar_lote",
        "predios.activar_lote",
        "produccion.add_siembra",
        "produccion.view_siembra",
        "produccion.change_siembra",
        "produccion.add_cosecha",
        "produccion.view_cosecha",
        "produccion.change_cosecha",
        "produccion.confirmar_siembra",
        "produccion.add_cultivo",
        "produccion.view_cultivo",
        "produccion.change_cultivo",
        "produccion.add_unidadmedida",
        "produccion.view_unidadmedida",
        "produccion.change_unidadmedida",
        "produccion.add_unidadpermitida",
        "produccion.view_unidadpermitida",
        "produccion.change_unidadpermitida",
        "produccion.delete_unidadpermitida",
        "produccion.view_historial_productivo",
        "produccion.exportar_reporte_productividad",
        "auditoria.view_auditoria",
    ),
    "Supervisor": (
        "usuarios.view_usuario",
        "predios.add_predio",
        "predios.view_predio",
        "predios.change_predio",
        "predios.desactivar_predio",
        "predios.activar_predio",
        "predios.add_sector",
        "predios.view_sector",
        "predios.change_sector",
        "predios.desactivar_sector",
        "predios.activar_sector",
        "predios.add_lote",
        "predios.view_lote",
        "predios.change_lote",
        "predios.desactivar_lote",
        "predios.activar_lote",
        "produccion.add_siembra",
        "produccion.view_siembra",
        "produccion.change_siembra",
        "produccion.add_cosecha",
        "produccion.view_cosecha",
        "produccion.change_cosecha",
        "produccion.confirmar_siembra",
        "produccion.view_cultivo",
        "produccion.view_unidadmedida",
        "produccion.view_historial_productivo",
        "auditoria.view_auditoria",
    ),
    "Operario": (
        "predios.view_predio",
        "predios.view_sector",
        "predios.view_lote",
        "produccion.add_siembra",
        "produccion.view_siembra",
        "produccion.add_cosecha",
        "produccion.view_cosecha",
        "produccion.view_cultivo",
        "produccion.view_unidadmedida",
        "produccion.view_historial_productivo",
    ),
    "Calidad": (
        "predios.view_predio",
        "predios.view_sector",
        "predios.view_lote",
        "produccion.add_siembra",
        "produccion.view_siembra",
        "produccion.add_cosecha",
        "produccion.view_cosecha",
        "produccion.view_cultivo",
        "produccion.view_unidadmedida",
        "produccion.confirmar_siembra",
        "produccion.view_historial_productivo",
        "produccion.exportar_reporte_productividad",
        "auditoria.view_auditoria",
    ),
}


def sincronizar_grupos_roles(sender, **kwargs):
    del kwargs

    if sender.label != "auditoria":
        return

    permisos = {
        f"{permiso.content_type.app_label}.{permiso.codename}": permiso
        for permiso in Permission.objects.select_related("content_type").all()
    }

    for nombre_rol, codigos_permisos in ROLE_PERMISSIONS.items():
        faltantes = set(codigos_permisos) - permisos.keys()
        if faltantes:
            raise ImproperlyConfigured(
                f"Faltan permisos para el rol {nombre_rol}: "
                f"{', '.join(sorted(faltantes))}"
            )

        grupo, _ = Group.objects.get_or_create(name=nombre_rol)
        grupo.permissions.set(
            [permisos[codigo] for codigo in codigos_permisos]
        )


def validar_rol_exclusivo(sender, instance, action, pk_set, **kwargs):
    del kwargs

    if sender is not apps.get_model("usuarios", "Usuario").groups.through:
        return

    if action != "pre_add" or not pk_set:
        return

    nuevos_roles = set(
        Group.objects.filter(pk__in=pk_set, name__in=ROLE_PERMISSIONS).values_list(
            "pk", flat=True
        )
    )
    roles_existentes = set(
        instance.groups.filter(name__in=ROLE_PERMISSIONS)
        .exclude(pk__in=pk_set)
        .values_list("pk", flat=True)
    )

    if len(nuevos_roles) > 1 or (nuevos_roles and roles_existentes):
        raise ValidationError("Un usuario solo puede tener un rol de negocio.")


def registrar_sincronizacion_roles():
    post_migrate.connect(
        sincronizar_grupos_roles,
        sender=apps.get_app_config("auditoria"),
        dispatch_uid="usuarios.sincronizar_grupos_roles",
    )
    m2m_changed.connect(
        validar_rol_exclusivo,
        sender=apps.get_model("usuarios", "Usuario").groups.through,
        dispatch_uid="usuarios.validar_rol_exclusivo",
    )
