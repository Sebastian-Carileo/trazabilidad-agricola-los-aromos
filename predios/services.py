from predios.models import Predio, Sector, Lote

from auditoria.services import registrar_auditoria, registrar_edicion

from auditoria.constants import ACCION_CREAR, OBJETO_PREDIO, OBJETO_SECTOR, OBJETO_LOTE
from usuarios.permissions import require_permission


def crear_predio(usuario, nombre, superficie_total):
    require_permission(usuario, "predios.add_predio")

    predio = Predio.objects.create(nombre=nombre, superficie_total=superficie_total)

    registrar_auditoria(
        usuario=usuario,
        accion=ACCION_CREAR,
        tipo_objeto=OBJETO_PREDIO,
        objeto_afectado=predio.nombre,
        objeto_id=predio.pk,
        valor_nuevo=(f"Predio creado con " f"{predio.superficie_total} m²"),
    )

    return predio


def actualizar_predio(usuario, predio, nombre, superficie_total):
    require_permission(usuario, "predios.change_predio")

    cambios = {
        "nombre": (predio.nombre, nombre),
        "superficie_total": (predio.superficie_total, superficie_total),
    }

    predio.nombre = nombre
    predio.superficie_total = superficie_total
    predio.save()

    registrar_edicion(
        usuario=usuario,
        tipo_objeto=OBJETO_PREDIO,
        objeto_afectado=predio.nombre,
        objeto_id=predio.pk,
        cambios=cambios,
    )

    return predio


def crear_sector(usuario, predio, nombre, superficie):
    require_permission(usuario, "predios.add_sector")

    sector = Sector.objects.create(predio=predio, nombre=nombre, superficie=superficie)

    registrar_auditoria(
        usuario=usuario,
        accion=ACCION_CREAR,
        tipo_objeto=OBJETO_SECTOR,
        objeto_afectado=f"{predio.nombre} / {sector.nombre}",
        objeto_id=sector.pk,
        valor_nuevo=(f"Sector creado con superficie " f"{sector.superficie} m²"),
    )

    return sector


def actualizar_sector(usuario, sector, predio, nombre, superficie):
    require_permission(usuario, "predios.change_sector")

    cambios = {
        "predio": (
            f"{sector.predio.pk}: {sector.predio.nombre}",
            f"{predio.pk}: {predio.nombre}",
        ),
        "nombre": (sector.nombre, nombre),
        "superficie": (sector.superficie, superficie),
    }

    sector.predio = predio
    sector.nombre = nombre
    sector.superficie = superficie
    sector.save()

    registrar_edicion(
        usuario=usuario,
        tipo_objeto=OBJETO_SECTOR,
        objeto_afectado=f"{predio.nombre} / {sector.nombre}",
        objeto_id=sector.pk,
        cambios=cambios,
    )

    return sector


def crear_lote(usuario, sector, nombre, superficie):
    require_permission(usuario, "predios.add_lote")

    lote = Lote.objects.create(
        sector=sector,
        nombre=nombre,
        superficie=superficie,
    )

    registrar_auditoria(
        usuario=usuario,
        accion=ACCION_CREAR,
        tipo_objeto=OBJETO_LOTE,
        objeto_afectado=(
            f"{sector.predio.nombre} / {sector.nombre} / {lote.nombre}"
        ),
        objeto_id=lote.pk,
        valor_nuevo=(f"Lote creado con superficie " f"{lote.superficie} m²"),
    )

    return lote


def actualizar_lote(usuario, lote, sector, nombre, superficie):
    require_permission(usuario, "predios.change_lote")

    cambios = {
        "sector": (
            f"{lote.sector.pk}: {lote.sector.nombre}",
            f"{sector.pk}: {sector.nombre}",
        ),
        "nombre": (lote.nombre, nombre),
        "superficie": (lote.superficie, superficie),
    }

    lote.sector = sector
    lote.nombre = nombre
    lote.superficie = superficie
    lote.save()

    registrar_edicion(
        usuario=usuario,
        tipo_objeto=OBJETO_LOTE,
        objeto_afectado=(
            f"{sector.predio.nombre} / {sector.nombre} / {lote.nombre}"
        ),
        objeto_id=lote.pk,
        cambios=cambios,
    )

    return lote
