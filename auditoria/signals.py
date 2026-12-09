from django.contrib.auth import get_user_model
from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from django.dispatch import receiver

from .constants import (
    ACCION_LOGIN,
    ACCION_LOGIN_FALLIDO,
    ACCION_LOGOUT,
    OBJETO_USUARIO,
)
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


@receiver(user_login_failed, dispatch_uid="auditoria_user_login_failed")
def auditar_inicio_sesion_fallido(sender, credentials, request=None, **kwargs):
    """Audita intentos fallidos de usuarios existentes; nunca guarda la contraseña.

    Los intentos con usuarios inexistentes no pueden asociarse a un usuario, por lo
    que quedan solo en los registros de django-axes.
    """
    modelo = get_user_model()
    identificador = (credentials or {}).get(modelo.USERNAME_FIELD)
    if not identificador:
        return

    usuario = modelo._default_manager.filter(
        **{modelo.USERNAME_FIELD: identificador}
    ).first()
    if usuario is None:
        return

    ip = request.META.get("REMOTE_ADDR") if request is not None else None
    registrar_auditoria(
        usuario=usuario,
        accion=ACCION_LOGIN_FALLIDO,
        tipo_objeto=OBJETO_USUARIO,
        objeto_afectado=_etiqueta_usuario(usuario),
        objeto_id=usuario.pk,
        valor_nuevo=f"Intento de inicio de sesión fallido desde {ip or 'IP desconocida'}",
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
