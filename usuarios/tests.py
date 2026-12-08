from django.test import TestCase
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.urls import reverse

from auditoria.models import Auditoria

from .models import Usuario
from .services import (
    activar_usuario,
    asignar_rol,
    actualizar_usuario,
    cambiar_contrasena,
    crear_usuario,
    desactivar_usuario,
    quitar_rol,
)


class UsuarioAuditTests(TestCase):
    def setUp(self):
        self.actor = Usuario.objects.create_user(
            username="actor",
            password="Actor-password-2026!",
            rut="10000000-1",
        )
        self.actor.groups.add(Group.objects.get(name="Administrador"))
        self.usuario = Usuario.objects.create_user(
            username="operario",
            password="Operario-password-2026!",
            rut="20000000-2",
        )

    def test_lista_usuarios_muestra_metricas_y_roles_dinamicos(self):
        self.usuario.groups.add(Group.objects.get(name="Supervisor"))
        self.client.force_login(self.actor)

        response = self.client.get(reverse("usuarios:lista"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_usuarios"], 2)
        self.assertEqual(response.context["total_administradores"], 1)
        self.assertEqual(response.context["total_operarios"], 0)
        self.assertEqual(response.context["porcentaje_activos"], 100)
        self.assertContains(response, "Administrador")
        self.assertContains(response, "badge--role-administrador")
        self.assertContains(response, "badge--role-supervisor")
        self.assertContains(response, "logo-jacaranda.png")

    def test_crear_usuario_audita_sin_exponer_contrasena(self):
        password = "Cuenta-segura-2026!"

        usuario = crear_usuario(
            self.actor,
            username="nuevo",
            password=password,
            rut="30000000-3",
            first_name="Nuevo",
            last_name="Operario",
            email="nuevo@example.com",
        )

        auditoria = Auditoria.objects.get(
            usuario=self.actor,
            accion="CREAR",
            tipo_objeto="USUARIO",
            objeto_id=usuario.pk,
        )

        self.assertTrue(usuario.check_password(password))
        self.assertNotIn(password, auditoria.valor_nuevo)

    def test_actualizar_usuario_registra_cambios_de_perfil(self):
        actualizar_usuario(
            self.actor,
            self.usuario,
            username="operario-nuevo",
            rut="20000000-2",
            first_name="Ana",
            last_name="Rojas",
            email="ana@example.com",
        )

        auditoria = Auditoria.objects.get(
            usuario=self.actor,
            accion="EDITAR",
            tipo_objeto="USUARIO",
            objeto_id=self.usuario.pk,
        )

        self.assertIn('"username": "operario"', auditoria.valor_anterior)
        self.assertIn('"username": "operario-nuevo"', auditoria.valor_nuevo)

    def test_desactivar_y_activar_usuario_queda_auditado(self):
        desactivar_usuario(self.actor, self.usuario)
        activar_usuario(self.actor, self.usuario)

        eventos = list(
            Auditoria.objects.filter(
                usuario=self.actor,
                tipo_objeto="USUARIO",
                objeto_id=self.usuario.pk,
            )
            .order_by("pk")
            .values_list("accion", "valor_anterior", "valor_nuevo")
        )

        self.assertEqual(
            eventos,
            [
                ("DESACTIVAR", "Activo", "Inactivo"),
                ("ACTIVAR", "Inactivo", "Activo"),
            ],
        )

    def test_cambiar_contrasena_audita_sin_guardar_el_secreto(self):
        contrasena_nueva = "Nueva-clave-segura-2026!"

        cambiar_contrasena(self.actor, self.usuario, contrasena_nueva)

        auditoria = Auditoria.objects.get(
            usuario=self.actor,
            accion="EDITAR",
            tipo_objeto="USUARIO",
            objeto_id=self.usuario.pk,
        )

        self.assertTrue(self.usuario.check_password(contrasena_nueva))
        self.assertNotIn(contrasena_nueva, auditoria.valor_nuevo)
        self.assertEqual(
            auditoria.valor_nuevo,
            "Contraseña actualizada; el secreto no se almacena",
        )

    def test_asignar_y_quitar_rol_queda_auditado(self):
        asignar_rol(self.actor, self.usuario, "Operario")
        quitar_rol(self.actor, self.usuario, "Operario")

        acciones = list(
            Auditoria.objects.filter(
                usuario=self.actor,
                tipo_objeto="USUARIO",
                objeto_id=self.usuario.pk,
            )
            .order_by("pk")
            .values_list("accion", flat=True)
        )

        self.assertEqual(acciones, ["ASIGNAR_ROL", "QUITAR_ROL"])

    def test_usuario_sin_permiso_no_puede_actualizar_usuarios(self):
        with self.assertRaises(PermissionDenied):
            actualizar_usuario(
                self.usuario,
                self.actor,
                username="sin-permiso",
                rut=self.actor.rut,
                first_name="",
                last_name="",
                email="",
            )

        self.actor.refresh_from_db()
        self.assertEqual(self.actor.username, "actor")

    def test_usuario_no_puede_recibir_un_segundo_rol(self):
        self.usuario.groups.add(Group.objects.get(name="Operario"))

        with self.assertRaises(ValidationError):
            asignar_rol(self.actor, self.usuario, "Supervisor")

        self.assertEqual(
            list(self.usuario.groups.values_list("name", flat=True)),
            ["Operario"],
        )

    def test_usuario_no_puede_recibir_dos_grupos_de_rol_directamente(self):
        with self.assertRaises(ValidationError):
            with transaction.atomic():
                self.usuario.groups.add(
                    Group.objects.get(name="Operario"),
                    Group.objects.get(name="Calidad"),
                )

        self.assertFalse(self.usuario.groups.exists())

    def test_grupos_reciben_permisos_de_la_matriz(self):
        administrador = Group.objects.get(name="Administrador")
        supervisor = Group.objects.get(name="Supervisor")
        operario = Group.objects.get(name="Operario")
        calidad = Group.objects.get(name="Calidad")

        self.assertTrue(administrador.permissions.filter(codename="add_usuario").exists())
        self.assertTrue(
            administrador.permissions.filter(
                codename="add_unidadpermitida"
            ).exists()
        )
        self.assertTrue(
            administrador.permissions.filter(codename="view_auditoria").exists()
        )
        self.assertFalse(
            administrador.permissions.filter(codename="change_auditoria").exists()
        )
        self.assertFalse(
            administrador.permissions.filter(codename="add_auditoria").exists()
        )
        self.assertFalse(
            administrador.permissions.filter(codename="delete_auditoria").exists()
        )
        self.assertTrue(
            supervisor.permissions.filter(codename="change_siembra").exists()
        )
        self.assertFalse(
            operario.permissions.filter(codename="view_auditoria").exists()
        )
        self.assertTrue(
            calidad.permissions.filter(
                codename="exportar_reporte_productividad"
            ).exists()
        )


class AccesoTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            username="acceso",
            password="Clave-segura-2026!",
            rut="60000000-6",
            email="acceso@example.com",
        )

    def test_login_muestra_formulario_y_hoja_de_estilos_propia(self):
        response = self.client.get(reverse("login"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Usuario o correo")
        self.assertContains(response, "/static/usuarios/css/login.css")
        self.assertNotContains(response, "/admin/login/")

    def test_login_acepta_nombre_de_usuario(self):
        response = self.client.post(
            reverse("login"),
            {"username": "acceso", "password": "Clave-segura-2026!"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("predios:dashboard"))
        self.assertEqual(
            self.client.session["_auth_user_id"],
            str(self.usuario.pk),
        )

    def test_login_acepta_correo_electronico(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "ACCESO@example.com",
                "password": "Clave-segura-2026!",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("predios:dashboard"))

    def test_login_rechaza_credenciales_incorrectas(self):
        response = self.client.post(
            reverse("login"),
            {"username": "acceso", "password": "incorrecta"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Usuario o correo y contraseña incorrectos.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_vista_protegida_redirige_al_login_del_sistema(self):
        response = self.client.get(reverse("predios:dashboard"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/login/?next=/")
