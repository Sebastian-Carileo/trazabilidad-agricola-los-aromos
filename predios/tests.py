from decimal import Decimal

from django.test import TestCase
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.urls import reverse

from auditoria.models import Auditoria
from usuarios.models import Usuario

from .models import Lote, Predio, Sector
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
            rut="12345678-5",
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

    def test_calidad_puede_consultar_pero_no_crear_superficies(self):
        calidad = Usuario.objects.create_user(
            username="calidad-superficies-test",
            password="test-password",
            rut="60000000-4",
        )
        calidad.groups.add(Group.objects.get(name="Calidad"))

        self.assertTrue(calidad.has_perm("predios.view_predio"))
        self.assertTrue(calidad.has_perm("predios.view_sector"))
        self.assertTrue(calidad.has_perm("predios.view_lote"))
        with self.assertRaises(PermissionDenied):
            crear_predio(calidad, "Predio no autorizado", 100)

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
            rut="22345678-2",
        )

        with self.assertRaises(PermissionDenied):
            crear_predio(usuario_sin_rol, "Predio no autorizado", 100)

        self.assertFalse(
            Auditoria.objects.filter(objeto_afectado="Predio no autorizado").exists()
        )


class PrediosCreationViewTests(TestCase):
    def setUp(self):
        usuario = Usuario.objects.create_user(
            username="predios-view-test",
            password="test-password",
            rut="32345678-K",
        )
        usuario.groups.add(Group.objects.get(name="Supervisor"))
        self.client.force_login(usuario)

    def test_lista_muestra_predios_y_estructura_con_el_nuevo_diseno(self):
        predio = Predio.objects.create(nombre="Fundo Norte", superficie_total=100)
        sector = Sector.objects.create(
            predio=predio,
            nombre="Sector A",
            superficie=50,
        )
        Lote.objects.create(sector=sector, nombre="Lote 01", superficie=25)

        response = self.client.get(reverse("predios:lista_predios"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Fundo Norte")
        self.assertContains(response, "Sector A")
        self.assertContains(response, "Lote 01")
        self.assertContains(response, "logo-jacaranda.png")
        self.assertContains(response, 'aria-current="page"')

    def test_dashboard_muestra_totales_reales(self):
        Predio.objects.create(nombre="Fundo Norte", superficie_total=100)

        response = self.client.get(reverse("predios:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_predios"], 1)
        self.assertEqual(response.context["total_registros"], 0)
        self.assertContains(response, "Bienvenido")
        self.assertNotContains(response, "Sectores y lotes")
        self.assertContains(response, "Volver atrás")

    def test_crear_sector_sin_predios_explica_que_debe_crear_uno(self):
        response = self.client.get(reverse("predios:nuevo_sector"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aún no puedes crear un sector")
        self.assertContains(response, "Primero debes crear al menos un predio.")
        self.assertContains(response, reverse("predios:nuevo_predio"))

    def test_crear_lote_sin_sectores_muestra_el_requisito_previo(self):
        Predio.objects.create(nombre="Predio Norte", superficie_total=100)

        response = self.client.get(reverse("predios:nuevo_lote"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aún no puedes crear un lote")
        self.assertContains(response, "Primero debes crear al menos un sector.")
        self.assertContains(response, reverse("predios:nuevo_sector"))

    def test_formulario_sector_recomienda_porcentajes_del_espacio_disponible(self):
        predio = Predio.objects.create(nombre="Predio Norte", superficie_total=100)
        Sector.objects.create(predio=predio, nombre="Sector existente", superficie=30)

        response = self.client.get(reverse("predios:nuevo_sector"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["form"].area_allocation_data,
            {str(predio.pk): "70.00"},
        )
        self.assertContains(response, 'data-area-percentage="25"')
        self.assertContains(response, 'data-area-percentage="50"')
        self.assertContains(response, 'data-area-percentage="100"')

    def test_formulario_lote_recomienda_porcentajes_del_espacio_disponible(self):
        predio = Predio.objects.create(nombre="Predio Norte", superficie_total=100)
        sector = Sector.objects.create(
            predio=predio,
            nombre="Sector A",
            superficie=50,
        )
        Lote.objects.create(sector=sector, nombre="Lote existente", superficie=15)

        response = self.client.get(
            reverse("predios:nuevo_lote"),
            {"predio": predio.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["form"].area_allocation_data,
            {str(sector.pk): "35.00"},
        )
        self.assertEqual(
            list(
                response.context["form"]
                .fields["sector"]
                .queryset.values_list("pk", flat=True)
            ),
            [sector.pk],
        )
        self.assertContains(response, "Usa un porcentaje del espacio que aún está disponible.")

    def test_formulario_lote_no_muestra_sectores_hasta_elegir_predio(self):
        predio = Predio.objects.create(nombre="Predio Norte", superficie_total=100)
        Sector.objects.create(
            predio=predio,
            nombre="Sector A",
            superficie=50,
        )

        response = self.client.get(reverse("predios:nuevo_lote"))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["form"].fields["sector"].queryset.exists())
        self.assertContains(response, 'data-sector-select-parent')
        self.assertContains(response, 'data-sector-select')

    def test_formulario_lote_rechaza_sector_de_otro_predio(self):
        predio = Predio.objects.create(nombre="Predio Norte", superficie_total=100)
        otro_predio = Predio.objects.create(nombre="Predio Sur", superficie_total=100)
        sector = Sector.objects.create(
            predio=otro_predio,
            nombre="Sector Sur",
            superficie=50,
        )

        response = self.client.post(
            reverse("predios:nuevo_lote"),
            {
                "predio": predio.pk,
                "sector": sector.pk,
                "nombre": "Lote de otro predio",
                "superficie": "10",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Selecciona un sector válido.")
        self.assertFalse(Lote.objects.filter(nombre="Lote de otro predio").exists())

    def test_edicion_calcula_disponibilidad_excluyendo_la_superficie_actual(self):
        predio = Predio.objects.create(nombre="Predio Norte", superficie_total=100)
        sector = Sector.objects.create(
            predio=predio,
            nombre="Sector A",
            superficie=40,
        )
        Sector.objects.create(
            predio=predio,
            nombre="Sector B",
            superficie=20,
        )
        lote = Lote.objects.create(sector=sector, nombre="Lote 1", superficie=10)
        Lote.objects.create(sector=sector, nombre="Lote 2", superficie=15)

        sector_response = self.client.get(
            reverse("predios:editar_sector", args=[sector.pk])
        )
        lote_response = self.client.get(reverse("predios:editar_lote", args=[lote.pk]))

        self.assertEqual(
            sector_response.context["form"].area_allocation_data[str(predio.pk)],
            "80.00",
        )
        self.assertEqual(
            lote_response.context["form"].area_allocation_data[str(sector.pk)],
            "25.00",
        )

    def test_formulario_muestra_errores_amigables_si_faltan_campos(self):
        response = self.client.post(reverse("predios:nuevo_predio"), {})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ingresa el nombre del predio.")
        self.assertContains(response, "Ingresa la superficie total del predio.")
        self.assertFalse(Predio.objects.exists())

    def test_formulario_predio_no_muestra_seccion_de_superficie_disponible(self):
        response = self.client.get(reverse("predios:nuevo_predio"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "data-surface-allocation")
        self.assertNotContains(response, "Toda la superficie se encuentra en uso.")

    def test_sector_sin_predio_muestra_error_en_el_campo(self):
        Predio.objects.create(nombre="Predio Norte", superficie_total=100)

        response = self.client.post(
            reverse("predios:nuevo_sector"),
            {"nombre": "Sector A", "superficie": "50"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Selecciona el predio al que pertenece este sector.",
        )
        self.assertFalse(Sector.objects.exists())

    def test_lote_sin_sector_muestra_error_en_el_campo(self):
        predio = Predio.objects.create(nombre="Predio Norte", superficie_total=100)
        Sector.objects.create(predio=predio, nombre="Sector A", superficie=50)

        response = self.client.post(
            reverse("predios:nuevo_lote"),
            {
                "predio": predio.pk,
                "nombre": "Lote 1",
                "superficie": "25",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Selecciona el sector al que pertenece este lote.",
        )
        self.assertFalse(Lote.objects.exists())

    def test_crear_predio_sector_y_lote_con_datos_validos(self):
        response = self.client.post(
            reverse("predios:nuevo_predio"),
            {"nombre": "Predio Norte", "superficie_total": "100"},
            follow=True,
        )
        self.assertContains(response, "El predio se creó correctamente.")
        predio = Predio.objects.get(nombre="Predio Norte")

        response = self.client.post(
            reverse("predios:nuevo_sector"),
            {
                "predio": predio.pk,
                "nombre": "Sector A",
                "superficie": "50",
            },
            follow=True,
        )
        self.assertContains(response, "El sector se creó correctamente.")
        sector = Sector.objects.get(nombre="Sector A")

        response = self.client.post(
            reverse("predios:nuevo_lote"),
            {
                "predio": predio.pk,
                "sector": sector.pk,
                "nombre": "Lote 1",
                "superficie": "25",
            },
            follow=True,
        )

        self.assertContains(response, "El lote se creó correctamente.")
        self.assertTrue(Lote.objects.filter(nombre="Lote 1", sector=sector).exists())

    def test_crear_superficies_en_hectareas_las_guarda_en_metros_cuadrados(self):
        response = self.client.post(
            reverse("predios:nuevo_predio"),
            {
                "nombre": "Predio en hectáreas",
                "superficie_total": "2",
                "unidad_superficie": "ha",
            },
            follow=True,
        )
        self.assertContains(response, "El predio se creó correctamente.")
        predio = Predio.objects.get(nombre="Predio en hectáreas")
        self.assertEqual(predio.superficie_total, 20000)

        response = self.client.post(
            reverse("predios:nuevo_sector"),
            {
                "predio": predio.pk,
                "nombre": "Sector en hectáreas",
                "superficie": "0.75",
                "unidad_superficie": "ha",
            },
            follow=True,
        )
        self.assertContains(response, "El sector se creó correctamente.")
        sector = Sector.objects.get(nombre="Sector en hectáreas")
        self.assertEqual(sector.superficie, 7500)

        response = self.client.post(
            reverse("predios:nuevo_lote"),
            {
                "predio": predio.pk,
                "sector": sector.pk,
                "nombre": "Lote en hectáreas",
                "superficie": "0.25",
                "unidad_superficie": "ha",
            },
            follow=True,
        )
        self.assertContains(response, "El lote se creó correctamente.")
        lote = Lote.objects.get(nombre="Lote en hectáreas")
        self.assertEqual(lote.superficie, 2500)

    def test_api_de_sectores_filtra_por_predio_y_entrega_disponibilidad(self):
        predio = Predio.objects.create(nombre="Predio Norte", superficie_total=100)
        sector = Sector.objects.create(
            predio=predio,
            nombre="Sector A",
            superficie=50,
        )
        Sector.objects.create(
            predio=Predio.objects.create(
                nombre="Predio Sur",
                superficie_total=100,
            ),
            nombre="Sector B",
            superficie=50,
        )
        Lote.objects.create(sector=sector, nombre="Lote existente", superficie=15)

        response = self.client.get(
            reverse("predios:sectores_por_predio"),
            {"predio": predio.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["results"],
            [{"id": sector.pk, "nombre": "Sector A", "disponible": "35.00"}],
        )

    def test_sector_no_se_puede_crear_si_el_predio_ya_esta_completo(self):
        predio = Predio.objects.create(nombre="Predio completo", superficie_total=100)
        Sector.objects.create(predio=predio, nombre="Sector completo", superficie=100)

        response = self.client.post(
            reverse("predios:nuevo_sector"),
            {
                "predio": predio.pk,
                "nombre": "Sector adicional",
                "superficie": "1",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Toda la superficie se encuentra en uso.")
        self.assertFalse(Sector.objects.filter(nombre="Sector adicional").exists())

    def test_lote_no_se_puede_crear_si_el_sector_ya_esta_completo(self):
        predio = Predio.objects.create(nombre="Predio Norte", superficie_total=100)
        sector = Sector.objects.create(
            predio=predio,
            nombre="Sector completo",
            superficie=50,
        )
        Lote.objects.create(sector=sector, nombre="Lote completo", superficie=50)

        response = self.client.post(
            reverse("predios:nuevo_lote"),
            {
                "predio": predio.pk,
                "sector": sector.pk,
                "nombre": "Lote adicional",
                "superficie": "1",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Toda la superficie se encuentra en uso.")
        self.assertFalse(Lote.objects.filter(nombre="Lote adicional").exists())

    def test_superficie_en_m2_rechaza_mas_de_dos_decimales(self):
        response = self.client.post(
            reverse("predios:nuevo_predio"),
            {
                "nombre": "Predio con precisión inválida",
                "superficie_total": "10.001",
                "unidad_superficie": "m2",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "En m², ingresa como máximo 2 decimales.")
        self.assertFalse(
            Predio.objects.filter(nombre="Predio con precisión inválida").exists()
        )

    def test_hectarea_con_seis_decimales_se_convierte_a_un_centesimo_de_m2(self):
        response = self.client.post(
            reverse("predios:nuevo_predio"),
            {
                "nombre": "Predio de precisión mínima",
                "superficie_total": "0.000001",
                "unidad_superficie": "ha",
            },
            follow=True,
        )

        self.assertContains(response, "El predio se creó correctamente.")
        predio = Predio.objects.get(nombre="Predio de precisión mínima")
        self.assertEqual(predio.superficie_total, Decimal("0.01"))


class PrediosAdminSurfaceUnitTests(TestCase):
    def setUp(self):
        usuario = Usuario.objects.create_user(
            username="predios-admin-surface-test",
            password="test-password",
            rut="32345678-K",
        )
        usuario.is_staff = True
        usuario.is_superuser = True
        usuario.save(update_fields=["is_staff", "is_superuser"])
        self.client.force_login(usuario)

    def test_admin_acepta_hectareas_y_guarda_el_equivalente_en_m2(self):
        response = self.client.get(reverse("admin:predios_predio_add"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Hectáreas (ha)")
        self.assertContains(response, "surface-units.js")

        response = self.client.post(
            reverse("admin:predios_predio_add"),
            {
                "nombre": "Predio creado desde admin",
                "superficie_total": "0.75",
                "unidad_superficie": "ha",
                "_save": "Guardar",
            },
        )

        self.assertEqual(response.status_code, 302)
        predio = Predio.objects.get(nombre="Predio creado desde admin")
        self.assertEqual(predio.superficie_total, 7500)
