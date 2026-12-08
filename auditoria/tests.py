from django.contrib.admin.sites import AdminSite
from django.test import RequestFactory
from django.test import TestCase

from usuarios.models import Usuario

from .admin import AuditoriaAdmin
from .models import Auditoria


class AutenticacionAuditTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            username="usuario-login",
            password="Login-seguro-2026!",
            rut="60000000-4",
        )

    def test_login_y_logout_exitosos_se_registran(self):
        self.assertTrue(
            self.client.login(
                username="usuario-login",
                password="Login-seguro-2026!",
            )
        )

        self.client.logout()

        acciones = list(
            Auditoria.objects.filter(
                usuario=self.usuario,
                tipo_objeto="USUARIO",
                objeto_id=self.usuario.pk,
            )
            .order_by("pk")
            .values_list("accion", flat=True)
        )

        self.assertEqual(acciones, ["LOGIN", "LOGOUT"])

    def test_logout_anonimo_no_crea_auditoria(self):
        self.client.logout()

        self.assertFalse(Auditoria.objects.exists())

    def test_auditoria_es_solo_lectura_incluso_para_superusuario(self):
        request = RequestFactory().get("/admin/")
        request.user = Usuario(
            username="admin-tecnico",
            is_active=True,
            is_superuser=True,
        )
        model_admin = AuditoriaAdmin(Auditoria, AdminSite())

        self.assertTrue(model_admin.has_view_permission(request))
        self.assertFalse(model_admin.has_add_permission(request))
        self.assertFalse(model_admin.has_change_permission(request))
        self.assertFalse(model_admin.has_delete_permission(request))
