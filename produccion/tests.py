from django.test import TestCase
from django.contrib.auth.models import Group

from auditoria.models import Auditoria
from predios.services import crear_lote, crear_predio, crear_sector
from usuarios.models import Usuario

from .models import Cultivo, UnidadMedida
from .services import (
    actualizar_cosecha,
    actualizar_cultivo,
    actualizar_siembra,
    actualizar_unidad_medida,
    crear_cultivo,
    crear_unidad_medida,
    registrar_cosecha,
    registrar_siembra,
)


class ProduccionAuditTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            username="produccion-audit-test",
            password="test-password",
            rut="98765432-1",
        )
        self.usuario.groups.add(Group.objects.get(name="Supervisor"))
        predio = crear_predio(self.usuario, "Predio Norte", 100)
        sector = crear_sector(self.usuario, predio, "Sector A", 50)
        self.lote = crear_lote(self.usuario, sector, "Lote 1", 25)
        self.cultivo = Cultivo.objects.create(nombre="Tomate")
        self.unidad_medida = UnidadMedida.objects.create(nombre="kg")

    def test_registrar_siembra_guarda_su_id_en_auditoria(self):
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_medida,
            10,
            "2026-01-01",
        )

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            tipo_objeto="SIEMBRA",
            objeto_id=siembra.pk,
        )

        self.assertEqual(
            auditoria.objeto_afectado,
            (
                f"{self.cultivo.nombre} - "
                f"Predio Norte / Sector A / {self.lote.nombre}"
            ),
        )

    def test_registrar_cosecha_guarda_su_id_en_auditoria(self):
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_medida,
            10,
            "2026-01-01",
        )

        cosecha = registrar_cosecha(
            self.usuario,
            siembra,
            self.unidad_medida,
            5,
            "2026-02-01",
        )

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            tipo_objeto="COSECHA",
            objeto_id=cosecha.pk,
        )

        self.assertEqual(
            auditoria.objeto_afectado,
            (
                f"{self.cultivo.nombre} - "
                f"Predio Norte / Sector A / {self.lote.nombre}"
            ),
        )

    def test_etiqueta_completa_cabe_con_nombres_maximos(self):
        nombre_predio = "P" * 100
        nombre_sector = "S" * 100
        nombre_lote = "L" * 100
        nombre_cultivo = "C" * 100

        predio = crear_predio(self.usuario, nombre_predio, 100)
        sector = crear_sector(self.usuario, predio, nombre_sector, 50)
        lote = crear_lote(self.usuario, sector, nombre_lote, 25)
        cultivo = Cultivo.objects.create(nombre=nombre_cultivo)
        siembra = registrar_siembra(
            self.usuario,
            lote,
            cultivo,
            self.unidad_medida,
            10,
            "2026-01-01",
        )

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            tipo_objeto="SIEMBRA",
            objeto_id=siembra.pk,
        )

        self.assertEqual(
            auditoria.objeto_afectado,
            f"{nombre_cultivo} - {nombre_predio} / "
            f"{nombre_sector} / {nombre_lote}",
        )
        self.assertLessEqual(len(auditoria.objeto_afectado), 512)

    def test_crear_y_actualizar_catalogos_registra_auditorias(self):
        administrador = Usuario.objects.create_user(
            username="admin-catalogos",
            password="test-password",
            rut="88765432-1",
        )
        administrador.groups.add(Group.objects.get(name="Administrador"))
        cultivo = crear_cultivo(administrador, "Papa")
        unidad = crear_unidad_medida(administrador, "saco")

        actualizar_cultivo(administrador, cultivo, "Papa rosada")
        actualizar_unidad_medida(administrador, unidad, "caja")

        self.assertTrue(
            Auditoria.objects.filter(
                usuario=administrador,
                accion="CREAR",
                tipo_objeto="CULTIVO",
                objeto_id=cultivo.pk,
            ).exists()
        )
        self.assertTrue(
            Auditoria.objects.filter(
                usuario=administrador,
                accion="CREAR",
                tipo_objeto="UNIDAD_MEDIDA",
                objeto_id=unidad.pk,
            ).exists()
        )
        self.assertEqual(
            Auditoria.objects.get(
                usuario=administrador,
                accion="EDITAR",
                tipo_objeto="CULTIVO",
                objeto_id=cultivo.pk,
            ).objeto_afectado,
            "Papa rosada",
        )
        self.assertEqual(
            Auditoria.objects.get(
                usuario=administrador,
                accion="EDITAR",
                tipo_objeto="UNIDAD_MEDIDA",
                objeto_id=unidad.pk,
            ).objeto_afectado,
            "caja",
        )

    def test_actualizar_siembra_registra_cambios(self):
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_medida,
            10,
            "2026-01-01",
        )

        actualizar_siembra(
            self.usuario,
            siembra,
            self.lote,
            self.cultivo,
            self.unidad_medida,
            12,
            "2026-01-02",
        )

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            accion="EDITAR",
            tipo_objeto="SIEMBRA",
            objeto_id=siembra.pk,
        )

        self.assertIn('"cantidad_sembrada"', auditoria.valor_anterior)
        self.assertIn('"cantidad_sembrada"', auditoria.valor_nuevo)
        self.assertIn("10", auditoria.valor_anterior)
        self.assertIn("12", auditoria.valor_nuevo)
        self.assertIn("2026-01-01", auditoria.valor_anterior)
        self.assertIn("2026-01-02", auditoria.valor_nuevo)

    def test_actualizar_cosecha_registra_cambios(self):
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_medida,
            10,
            "2026-01-01",
        )
        cosecha = registrar_cosecha(
            self.usuario,
            siembra,
            self.unidad_medida,
            5,
            "2026-02-01",
        )

        actualizar_cosecha(
            self.usuario,
            cosecha,
            siembra,
            self.unidad_medida,
            8,
            "2026-02-02",
        )

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            accion="EDITAR",
            tipo_objeto="COSECHA",
            objeto_id=cosecha.pk,
        )

        self.assertIn('"cantidad_cosechada"', auditoria.valor_anterior)
        self.assertIn('"cantidad_cosechada"', auditoria.valor_nuevo)
        self.assertIn("5", auditoria.valor_anterior)
        self.assertIn("8", auditoria.valor_nuevo)
        self.assertIn("2026-02-01", auditoria.valor_anterior)
        self.assertIn("2026-02-02", auditoria.valor_nuevo)
