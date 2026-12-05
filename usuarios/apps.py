from django.apps import AppConfig


class UsuariosConfig(AppConfig):
    name = "usuarios"

    def ready(self):
        from .rbac import registrar_sincronizacion_roles

        registrar_sincronizacion_roles()
