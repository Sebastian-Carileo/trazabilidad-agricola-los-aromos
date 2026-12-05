from django.test import TestCase

from django.contrib.auth.models import Group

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
        self.usuario = Usuario.objects.create_user(
            username="operario",
            password="Operario-password-2026!",
            rut="20000000-2",
        )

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
        Group.objects.create(name="Operario")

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
