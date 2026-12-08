from produccion.models import Cosecha, Cultivo, Siembra, UnidadMedida
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from auditoria.services import registrar_auditoria, registrar_edicion

from auditoria.constants import (
    ACCION_CONFIRMAR,
    ACCION_CREAR,
    OBJETO_COSECHA,
    OBJETO_CULTIVO,
    OBJETO_SIEMBRA,
    OBJETO_UNIDAD_MEDIDA,
)
from usuarios.permissions import require_permission


def _ruta_lote(lote):
    return (
        f"{lote.sector.predio.nombre} / "
        f"{lote.sector.nombre} / "
        f"{lote.nombre}"
    )


def crear_cultivo(usuario, nombre):
    require_permission(usuario, "produccion.add_cultivo")

    cultivo = Cultivo(nombre=nombre)
    cultivo.full_clean()
    cultivo.save()

    registrar_auditoria(
        usuario=usuario,
        accion=ACCION_CREAR,
        tipo_objeto=OBJETO_CULTIVO,
        objeto_afectado=cultivo.nombre,
        objeto_id=cultivo.pk,
        valor_nuevo=f"Cultivo creado: {cultivo.nombre}",
    )

    return cultivo


def actualizar_cultivo(usuario, cultivo, nombre):
    require_permission(usuario, "produccion.change_cultivo")

    cambios = {"nombre": (cultivo.nombre, nombre)}

    cultivo.nombre = nombre
    cultivo.full_clean()
    cultivo.save()

    registrar_edicion(
        usuario=usuario,
        tipo_objeto=OBJETO_CULTIVO,
        objeto_afectado=cultivo.nombre,
        objeto_id=cultivo.pk,
        cambios=cambios,
    )

    return cultivo


def crear_unidad_medida(usuario, nombre):
    require_permission(usuario, "produccion.add_unidadmedida")

    unidad_medida = UnidadMedida(nombre=nombre)
    unidad_medida.full_clean()
    unidad_medida.save()

    registrar_auditoria(
        usuario=usuario,
        accion=ACCION_CREAR,
        tipo_objeto=OBJETO_UNIDAD_MEDIDA,
        objeto_afectado=unidad_medida.nombre,
        objeto_id=unidad_medida.pk,
        valor_nuevo=f"Unidad de medida creada: {unidad_medida.nombre}",
    )

    return unidad_medida


def actualizar_unidad_medida(usuario, unidad_medida, nombre):
    require_permission(usuario, "produccion.change_unidadmedida")

    cambios = {"nombre": (unidad_medida.nombre, nombre)}

    unidad_medida.nombre = nombre
    unidad_medida.full_clean()
    unidad_medida.save()

    registrar_edicion(
        usuario=usuario,
        tipo_objeto=OBJETO_UNIDAD_MEDIDA,
        objeto_afectado=unidad_medida.nombre,
        objeto_id=unidad_medida.pk,
        cambios=cambios,
    )

    return unidad_medida


def registrar_siembra(
    usuario,
    lote,
    cultivo,
    unidad_medida,
    cantidad_sembrada,
    fecha_siembra,
):
    require_permission(usuario, "produccion.add_siembra")

    """
    Registra una nueva siembra
    y genera automáticamente la auditoría.
    """

    es_operario = (
        not usuario.is_superuser
        and usuario.groups.filter(name="Operario").exists()
    )
    with transaction.atomic():
        siembra = Siembra.objects.create(
            lote=lote,
            usuario=usuario,
            cultivo=cultivo,
            unidad_medida=unidad_medida,
            cantidad_sembrada=cantidad_sembrada,
            fecha_siembra=fecha_siembra,
        )

        registrar_auditoria(
            usuario=usuario,
            accion=ACCION_CREAR,
            tipo_objeto=OBJETO_SIEMBRA,
            objeto_afectado=f"{cultivo.nombre} - {_ruta_lote(lote)}",
            objeto_id=siembra.pk,
            valor_nuevo=(
                f"Siembra registrada: "
                f"{cantidad_sembrada} "
                f"{unidad_medida.nombre}"
            ),
        )

        if not es_operario:
            confirmar_siembra(usuario, siembra)

    return siembra


def confirmar_siembra(usuario, siembra):
    require_permission(usuario, "produccion.confirmar_siembra")

    if siembra.estado == Siembra.Estado.CONFIRMADA:
        raise ValidationError("La siembra ya está confirmada.")

    if siembra.estado != Siembra.Estado.PENDIENTE:
        raise ValidationError(
            "Solo pueden confirmarse siembras pendientes de confirmación."
        )

    siembra.estado = Siembra.Estado.CONFIRMADA
    siembra.confirmada_por = usuario
    siembra.confirmada_en = timezone.now()
    siembra.save(update_fields=["estado", "confirmada_por", "confirmada_en"])

    registrar_auditoria(
        usuario=usuario,
        accion=ACCION_CONFIRMAR,
        tipo_objeto=OBJETO_SIEMBRA,
        objeto_afectado=(
            f"{siembra.cultivo.nombre} - {_ruta_lote(siembra.lote)}"
        ),
        objeto_id=siembra.pk,
        valor_anterior="Pendiente de confirmación",
        valor_nuevo=f"Confirmada por {usuario.get_full_name() or usuario.username}",
    )

    return siembra


def actualizar_siembra(
    usuario,
    siembra,
    lote,
    cultivo,
    unidad_medida,
    cantidad_sembrada,
    fecha_siembra,
):
    require_permission(usuario, "produccion.change_siembra")

    cambios = {
        "lote": (_ruta_lote(siembra.lote), _ruta_lote(lote)),
        "cultivo": (
            f"{siembra.cultivo.pk}: {siembra.cultivo.nombre}",
            f"{cultivo.pk}: {cultivo.nombre}",
        ),
        "unidad_medida": (
            f"{siembra.unidad_medida.pk}: {siembra.unidad_medida.nombre}",
            f"{unidad_medida.pk}: {unidad_medida.nombre}",
        ),
        "cantidad_sembrada": (siembra.cantidad_sembrada, cantidad_sembrada),
        "fecha_siembra": (siembra.fecha_siembra, fecha_siembra),
    }

    siembra.lote = lote
    siembra.cultivo = cultivo
    siembra.unidad_medida = unidad_medida
    siembra.cantidad_sembrada = cantidad_sembrada
    siembra.fecha_siembra = fecha_siembra
    siembra.save()

    registrar_edicion(
        usuario=usuario,
        tipo_objeto=OBJETO_SIEMBRA,
        objeto_afectado=f"{cultivo.nombre} - {_ruta_lote(lote)}",
        objeto_id=siembra.pk,
        cambios=cambios,
    )

    return siembra


def registrar_cosecha(
    usuario,
    siembra,
    unidad_medida,
    cantidad_cosechada,
    fecha_cosecha,
):
    require_permission(usuario, "produccion.add_cosecha")

    if siembra.estado != Siembra.Estado.CONFIRMADA:
        raise ValidationError("Solo se puede cosechar una siembra confirmada.")

    """
    Registra una nueva cosecha
    y genera automáticamente la auditoría.
    """

    cosecha = Cosecha.objects.create(
        siembra=siembra,
        usuario=usuario,
        unidad_medida=unidad_medida,
        cantidad_cosechada=cantidad_cosechada,
        fecha_cosecha=fecha_cosecha,
    )

    registrar_auditoria(
        usuario=usuario,
        accion=ACCION_CREAR,
        tipo_objeto=OBJETO_COSECHA,
        objeto_afectado=f"{siembra.cultivo.nombre} - {_ruta_lote(siembra.lote)}",
        objeto_id=cosecha.pk,
        valor_nuevo=(
            f"Cosecha registrada: " f"{cantidad_cosechada} " f"{unidad_medida.nombre}"
        ),
    )

    return cosecha


def actualizar_cosecha(
    usuario,
    cosecha,
    siembra,
    unidad_medida,
    cantidad_cosechada,
    fecha_cosecha,
):
    require_permission(usuario, "produccion.change_cosecha")

    if siembra.estado != Siembra.Estado.CONFIRMADA:
        raise ValidationError("Solo se puede asociar una cosecha a una siembra confirmada.")

    cambios = {
        "siembra": (
            f"{cosecha.siembra.cultivo.nombre} - {_ruta_lote(cosecha.siembra.lote)}",
            f"{siembra.cultivo.nombre} - {_ruta_lote(siembra.lote)}",
        ),
        "unidad_medida": (
            f"{cosecha.unidad_medida.pk}: {cosecha.unidad_medida.nombre}",
            f"{unidad_medida.pk}: {unidad_medida.nombre}",
        ),
        "cantidad_cosechada": (
            cosecha.cantidad_cosechada,
            cantidad_cosechada,
        ),
        "fecha_cosecha": (cosecha.fecha_cosecha, fecha_cosecha),
    }

    cosecha.siembra = siembra
    cosecha.unidad_medida = unidad_medida
    cosecha.cantidad_cosechada = cantidad_cosechada
    cosecha.fecha_cosecha = fecha_cosecha
    cosecha.save()

    registrar_edicion(
        usuario=usuario,
        tipo_objeto=OBJETO_COSECHA,
        objeto_afectado=f"{siembra.cultivo.nombre} - {_ruta_lote(siembra.lote)}",
        objeto_id=cosecha.pk,
        cambios=cambios,
    )

    return cosecha
