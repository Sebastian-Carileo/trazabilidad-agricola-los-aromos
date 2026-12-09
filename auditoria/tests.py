from django.contrib.admin.sites import AdminSite
from django.test import RequestFactory
from django.test import TestCase
from django.urls import reverse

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
        self.client.force_login(self.usuario)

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

    def test_login_fallido_de_usuario_existente_se_audita_sin_contrasena(self):
        self.client.post(
            reverse("login"),
            {"username": "usuario-login", "password": "Contrasena-equivocada-1!"},
        )

        evento = Auditoria.objects.get(usuario=self.usuario, accion="LOGIN_FALLIDO")
        self.assertEqual(evento.objeto_id, self.usuario.pk)
        self.assertNotIn("Contrasena-equivocada-1!", evento.valor_nuevo)

    def test_login_fallido_de_usuario_inexistente_no_crea_auditoria(self):
        self.client.post(
            reverse("login"),
            {"username": "no-existe", "password": "Contrasena-equivocada-1!"},
        )

        self.assertFalse(Auditoria.objects.exists())

    def test_axes_bloquea_tras_tres_intentos_fallidos(self):
        datos = {"username": "usuario-login", "password": "Contrasena-equivocada-1!"}
        for _ in range(3):
            self.client.post(reverse("login"), datos)

        correcto = self.client.post(
            reverse("login"),
            {"username": "usuario-login", "password": "Login-seguro-2026!"},
        )

        self.assertEqual(correcto.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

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
