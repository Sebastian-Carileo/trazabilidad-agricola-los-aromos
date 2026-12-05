from django.test import TestCase
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied

from auditoria.models import Auditoria
from usuarios.models import Usuario

from .services import (
    actualizar_lote,
    actualizar_predio,
    actualizar_sector,
    crear_lote,
    crear_predio,
    crear_sector,
)


class PrediosAuditTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            username="predios-audit-test",
            password="test-password",
            rut="12345678-9",
        )
        self.usuario.groups.add(Group.objects.get(name="Supervisor"))

    def test_crear_predio_registra_su_id_en_auditoria(self):
        predio = crear_predio(self.usuario, "Predio Norte", 100)

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            tipo_objeto="PREDIO",
            objeto_id=predio.pk,
        )

        self.assertEqual(auditoria.objeto_afectado, predio.nombre)

    def test_crear_sector_registra_su_id_en_auditoria(self):
        predio = crear_predio(self.usuario, "Predio Norte", 100)

        sector = crear_sector(self.usuario, predio, "Sector A", 50)

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            tipo_objeto="SECTOR",
            objeto_id=sector.pk,
        )

        self.assertEqual(
            auditoria.objeto_afectado,
            f"{predio.nombre} / {sector.nombre}",
        )

    def test_crear_lote_registra_su_id_en_auditoria(self):
        predio = crear_predio(self.usuario, "Predio Norte", 100)
        sector = crear_sector(self.usuario, predio, "Sector A", 50)

        lote = crear_lote(self.usuario, sector, "Lote 1", 25)

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            tipo_objeto="LOTE",
            objeto_id=lote.pk,
        )

        self.assertEqual(
            auditoria.objeto_afectado,
            f"{predio.nombre} / {sector.nombre} / {lote.nombre}",
        )

    def test_actualizar_predio_registra_valores_anteriores_y_nuevos(self):
        predio = crear_predio(self.usuario, "Predio Norte", 100)

        actualizar_predio(self.usuario, predio, "Predio Sur", 120)

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            accion="EDITAR",
            tipo_objeto="PREDIO",
            objeto_id=predio.pk,
        )

        self.assertEqual(
            auditoria.valor_anterior,
            '{"nombre": "Predio Norte", "superficie_total": "100"}',
        )
        self.assertEqual(
            auditoria.valor_nuevo,
            '{"nombre": "Predio Sur", "superficie_total": 120}',
        )

    def test_actualizar_sector_registra_jerarquia_actualizada(self):
        predio = crear_predio(self.usuario, "Predio Norte", 100)
        sector = crear_sector(self.usuario, predio, "Sector A", 50)

        actualizar_sector(self.usuario, sector, predio, "Sector B", 60)

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            accion="EDITAR",
            tipo_objeto="SECTOR",
            objeto_id=sector.pk,
        )

        self.assertEqual(auditoria.objeto_afectado, "Predio Norte / Sector B")
        self.assertIn('"nombre": "Sector A"', auditoria.valor_anterior)
        self.assertIn('"nombre": "Sector B"', auditoria.valor_nuevo)

    def test_actualizar_lote_registra_jerarquia_actualizada(self):
        predio = crear_predio(self.usuario, "Predio Norte", 100)
        sector = crear_sector(self.usuario, predio, "Sector A", 50)
        lote = crear_lote(self.usuario, sector, "Lote 1", 25)

        actualizar_lote(self.usuario, lote, sector, "Lote 2", 30)

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            accion="EDITAR",
            tipo_objeto="LOTE",
            objeto_id=lote.pk,
        )

        self.assertEqual(
            auditoria.objeto_afectado,
            "Predio Norte / Sector A / Lote 2",
        )
        self.assertIn('"nombre": "Lote 1"', auditoria.valor_anterior)
        self.assertIn('"nombre": "Lote 2"', auditoria.valor_nuevo)

    def test_usuario_sin_permiso_no_puede_crear_predio(self):
        usuario_sin_rol = Usuario.objects.create_user(
            username="sin-rol",
            password="test-password",
            rut="22345678-9",
        )

        with self.assertRaises(PermissionDenied):
            crear_predio(usuario_sin_rol, "Predio no autorizado", 100)

        self.assertFalse(
            Auditoria.objects.filter(objeto_afectado="Predio no autorizado").exists()
        )
