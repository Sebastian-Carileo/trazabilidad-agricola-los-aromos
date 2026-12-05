from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver

from .constants import ACCION_LOGIN, ACCION_LOGOUT, OBJETO_USUARIO
from .services import registrar_auditoria


def _etiqueta_usuario(usuario):
    return usuario.get_username()


@receiver(user_logged_in, dispatch_uid="auditoria_user_logged_in")
def auditar_inicio_sesion(sender, request, user, **kwargs):
    registrar_auditoria(
        usuario=user,
        accion=ACCION_LOGIN,
        tipo_objeto=OBJETO_USUARIO,
        objeto_afectado=_etiqueta_usuario(user),
        objeto_id=user.pk,
        valor_nuevo="Inicio de sesión exitoso",
    )


@receiver(user_logged_out, dispatch_uid="auditoria_user_logged_out")
def auditar_cierre_sesion(sender, request, user, **kwargs):
    if user is None or not user.is_authenticated:
        return

    registrar_auditoria(
        usuario=user,
        accion=ACCION_LOGOUT,
        tipo_objeto=OBJETO_USUARIO,
        objeto_afectado=_etiqueta_usuario(user),
        objeto_id=user.pk,
        valor_nuevo="Cierre de sesión",
    )
