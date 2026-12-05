import json

from .constants import ACCION_EDITAR
from .models import Auditoria


def registrar_auditoria(
    usuario,
    accion,
    tipo_objeto,
    objeto_afectado,
    objeto_id=None,
    valor_anterior=None,
    valor_nuevo=None,
):
    """
    Servicio centralizado para registrar eventos de auditoría.
    """

    return Auditoria.objects.create(
        usuario=usuario,
        accion=accion,
        tipo_objeto=tipo_objeto,
        objeto_afectado=objeto_afectado,
        objeto_id=objeto_id,
        valor_anterior=valor_anterior,
        valor_nuevo=valor_nuevo,
    )


def registrar_edicion(
    usuario,
    tipo_objeto,
    objeto_afectado,
    objeto_id,
    cambios,
):
    cambios = {
        campo: (valor_anterior, valor_nuevo)
        for campo, (valor_anterior, valor_nuevo) in cambios.items()
        if valor_anterior != valor_nuevo
    }

    if not cambios:
        return None

    valor_anterior = {
        campo: anterior for campo, (anterior, _) in cambios.items()
    }
    valor_nuevo = {campo: nuevo for campo, (_, nuevo) in cambios.items()}

    return registrar_auditoria(
        usuario=usuario,
        accion=ACCION_EDITAR,
        tipo_objeto=tipo_objeto,
        objeto_afectado=objeto_afectado,
        objeto_id=objeto_id,
        valor_anterior=json.dumps(valor_anterior, ensure_ascii=False, default=str),
        valor_nuevo=json.dumps(valor_nuevo, ensure_ascii=False, default=str),
    )
