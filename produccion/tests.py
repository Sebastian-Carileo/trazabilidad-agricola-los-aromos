from django.test import TestCase
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.urls import reverse

from auditoria.models import Auditoria
from predios.services import crear_lote, crear_predio, crear_sector
from usuarios.models import Usuario

from .forms import CosechaForm, CosechaRegistroForm, SiembraForm, SiembraRegistroForm
from .models import Cosecha, Cultivo, Siembra, UnidadMedida, UnidadPermitida
from .services import (
    actualizar_cosecha,
    actualizar_cultivo,
    actualizar_siembra,
    actualizar_unidad_medida,
    confirmar_siembra,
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
            rut="98765432-5",
        )
        self.usuario.groups.add(Group.objects.get(name="Calidad"))
        self.supervisor = Usuario.objects.create_user(
            username="supervisor-produccion-test",
            password="test-password",
            rut="12345678-5",
        )
        self.supervisor.groups.add(Group.objects.get(name="Supervisor"))
        self.predio = crear_predio(self.supervisor, "Predio Norte", 100)
        self.sector = crear_sector(self.supervisor, self.predio, "Sector A", 50)
        self.lote = crear_lote(self.supervisor, self.sector, "Lote 1", 25)
        self.cultivo = Cultivo.objects.get(nombre="Tomate")
        self.unidad_siembra = UnidadMedida.objects.get(nombre="Plantín (unidad)")
        self.unidad_cosecha = UnidadMedida.objects.get(nombre="Kilogramos (kg)")

    def crear_operario(self, username):
        operario = Usuario.objects.create_user(
            username=username,
            password="test-password",
            rut="87654321-4",
        )
        operario.groups.add(Group.objects.get(name="Operario"))
        return operario

    def test_formulario_siembra_conserva_campos_y_estilos_de_unidades(self):
        self.client.force_login(self.usuario)

        response = self.client.get(reverse("produccion:registrar_siembra"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Resumen de siembra")
        self.assertContains(response, 'name="predio"')
        self.assertContains(response, 'name="sector"')
        self.assertContains(response, 'name="lote"')
        self.assertContains(response, 'name="cultivo"')
        self.assertContains(response, "unidades_por_contexto.js")
        self.assertContains(response, "produccion/registro_siembra.js")
        self.assertContains(response, "Registrar siembra")
        self.assertContains(response, 'type="date"')
        self.assertContains(response, "/static/predios/js/site.js")

    def test_pestana_siembras_muestra_las_dos_opciones(self):
        self.client.force_login(self.usuario)

        response = self.client.get(reverse("produccion:nueva_siembra"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ver siembras activas")
        self.assertContains(response, "Registrar nueva siembra")
        self.assertContains(
            response,
            reverse("produccion:siembras_activas"),
        )
        self.assertContains(
            response,
            reverse("produccion:registrar_siembra"),
        )

    def test_sectores_y_lotes_se_cargan_segun_la_jerarquia(self):
        self.client.force_login(self.usuario)
        otro_predio = crear_predio(self.supervisor, "Predio Sur", 100)
        otro_sector = crear_sector(self.supervisor, otro_predio, "Sector B", 50)
        otro_lote = crear_lote(self.supervisor, otro_sector, "Lote 2", 25)

        sectores = self.client.get(
            reverse("produccion:sectores_por_predio"),
            {"predio": self.predio.pk},
        )
        lotes = self.client.get(
            reverse("produccion:lotes_por_sector"),
            {"sector": self.sector.pk},
        )

        self.assertEqual(sectores.status_code, 200)
        self.assertEqual(
            [item["id"] for item in sectores.json()["results"]],
            [self.sector.pk],
        )
        self.assertEqual(lotes.status_code, 200)
        self.assertEqual(
            [item["id"] for item in lotes.json()["results"]],
            [self.lote.pk],
        )
        self.assertNotIn(otro_lote.pk, [item["id"] for item in lotes.json()["results"]])

    def test_operario_registra_siembra_pendiente_desde_el_formulario_enriquecido(self):
        operario = self.crear_operario("operario-registro")
        self.client.force_login(operario)

        response = self.client.post(
            reverse("produccion:registrar_siembra"),
            {
                "predio": self.predio.pk,
                "sector": self.sector.pk,
                "lote": self.lote.pk,
                "cultivo": self.cultivo.pk,
                "unidad_medida": self.unidad_siembra.pk,
                "fecha_siembra": "2026-01-01",
                "cantidad_sembrada": "10",
            },
        )

        self.assertRedirects(response, reverse("produccion:nueva_siembra"))
        siembra = Siembra.objects.get(lote=self.lote)
        self.assertEqual(siembra.estado, Siembra.Estado.PENDIENTE)

    def test_supervisor_no_puede_confirmar_siembra(self):
        operario = self.crear_operario("operario-confirma-supervisor")
        siembra = registrar_siembra(
            operario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )

        self.client.force_login(self.supervisor)
        response = self.client.post(
            reverse("produccion:confirmar_siembra", args=[siembra.pk]),
            {"next": reverse("produccion:siembras_activas")},
        )

        siembra.refresh_from_db()
        self.assertEqual(response.status_code, 403)
        self.assertEqual(siembra.estado, Siembra.Estado.PENDIENTE)
        self.assertIsNone(siembra.confirmada_por)

    def test_calidad_puede_confirmar_siembra(self):
        operario = self.crear_operario("operario-confirma-calidad")
        siembra = registrar_siembra(
            operario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        calidad = Usuario.objects.create_user(
            username="calidad-confirmacion",
            password="test-password",
            rut="88765432-8",
        )
        calidad.groups.add(Group.objects.get(name="Calidad"))

        self.client.force_login(calidad)
        response = self.client.post(
            reverse("produccion:confirmar_siembra", args=[siembra.pk])
        )

        siembra.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(siembra.estado, Siembra.Estado.CONFIRMADA)
        self.assertEqual(siembra.confirmada_por, calidad)

    def test_calidad_debe_confirmar_su_siembra_antes_de_cosechar(self):
        calidad = Usuario.objects.create_user(
            username="calidad-produccion",
            password="test-password",
            rut="88765432-8",
        )
        calidad.groups.add(Group.objects.get(name="Calidad"))

        siembra = registrar_siembra(
            calidad,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        self.assertEqual(siembra.estado, Siembra.Estado.PENDIENTE)

        confirmar_siembra(calidad, siembra)
        cosecha = registrar_cosecha(
            calidad,
            siembra,
            self.unidad_cosecha,
            5,
            "2026-02-01",
        )

        self.assertTrue(calidad.has_perm("produccion.add_siembra"))
        self.assertTrue(calidad.has_perm("produccion.add_cosecha"))
        self.assertEqual(siembra.estado, Siembra.Estado.CONFIRMADA)
        self.assertEqual(siembra.confirmada_por, calidad)
        self.assertEqual(cosecha.siembra, siembra)

    def test_administrador_puede_sembrar_cosechar_y_autorizar_al_operario(self):
        administrador = Usuario.objects.create_user(
            username="administrador-produccion",
            password="test-password",
            rut="60000000-4",
        )
        administrador.groups.add(Group.objects.get(name="Administrador"))

        siembra_administrador = registrar_siembra(
            administrador,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        self.assertEqual(
            siembra_administrador.estado,
            Siembra.Estado.PENDIENTE,
        )
        confirmar_siembra(administrador, siembra_administrador)
        cosecha_administrador = registrar_cosecha(
            administrador,
            siembra_administrador,
            self.unidad_cosecha,
            5,
            "2026-02-01",
        )

        operario = self.crear_operario("operario-autorizado-admin")
        siembra_operario = registrar_siembra(
            operario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-02",
        )
        self.client.force_login(administrador)
        response = self.client.post(
            reverse("produccion:confirmar_siembra", args=[siembra_operario.pk])
        )
        siembra_operario.refresh_from_db()

        self.assertEqual(cosecha_administrador.siembra, siembra_administrador)
        self.assertEqual(siembra_administrador.estado, Siembra.Estado.CONFIRMADA)
        self.assertEqual(siembra_operario.confirmada_por, administrador)
        self.assertEqual(response.status_code, 302)

    def test_operario_no_recibe_boton_de_confirmacion(self):
        operario = self.crear_operario("operario-confirmacion")
        siembra = registrar_siembra(
            operario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        self.client.force_login(operario)
        response = self.client.get(reverse("produccion:siembras_activas"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Confirmar siembra")
        self.assertContains(
            response,
            "Esperando confirmación de la siembra para habilitar la cosecha.",
        )

        response = self.client.post(
            reverse("produccion:confirmar_siembra", args=[siembra.pk])
        )
        self.assertEqual(response.status_code, 403)

        confirmar_siembra(self.usuario, siembra)
        response = self.client.get(reverse("produccion:siembras_activas"))
        self.assertNotContains(
            response,
            "Esperando confirmación de la siembra para habilitar la cosecha.",
        )
        self.assertContains(
            response,
            f'{reverse("produccion:nueva_cosecha")}?siembra={siembra.pk}',
        )

    def test_operario_solo_puede_cosechar_siembra_confirmada(self):
        operario = self.crear_operario("operario-cosecha")
        siembra = registrar_siembra(
            operario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        self.assertTrue(operario.has_perm("produccion.add_cosecha"))
        with self.assertRaises(ValidationError):
            registrar_cosecha(
                operario,
                siembra,
                self.unidad_cosecha,
                5,
                "2026-02-01",
            )
        self.assertFalse(Cosecha.objects.filter(siembra=siembra).exists())

        confirmar_siembra(self.usuario, siembra)
        cosecha = registrar_cosecha(
            operario,
            siembra,
            self.unidad_cosecha,
            5,
            "2026-02-01",
        )
        self.assertEqual(cosecha.siembra, siembra)

    def test_calidad_debe_confirmar_su_siembra_antes_de_cosechar_en_el_historial(self):
        self.client.force_login(self.usuario)
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        self.assertEqual(siembra.estado, Siembra.Estado.PENDIENTE)
        confirmar_siembra(self.usuario, siembra)

        response = self.client.get(reverse("produccion:siembras_activas"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "active-sowing-card__badge--crop")
        self.assertContains(response, "active-sowing-card__badge--user")
        self.assertEqual(siembra.estado, Siembra.Estado.CONFIRMADA)
        self.assertContains(
            response,
            f'{reverse("produccion:nueva_cosecha")}?siembra={siembra.pk}',
        )
        self.assertTrue(
            CosechaRegistroForm()
            .fields["siembra"]
            .queryset.filter(pk=siembra.pk)
            .exists()
        )

        response = self.client.get(
            reverse("produccion:nueva_cosecha"),
            {"siembra": siembra.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["form"]["siembra"].value(),
            str(siembra.pk),
        )

    def test_administrador_puede_exportar_historial_csv(self):
        administrador = Usuario.objects.create_user(
            username="admin-exportacion",
            password="test-password",
            rut="60000000-4",
        )
        administrador.groups.add(Group.objects.get(name="Administrador"))
        self.client.force_login(administrador)

        historial = self.client.get(reverse("produccion:historial"))
        response = self.client.get(reverse("produccion:exportar"))

        self.assertContains(historial, "Exportar CSV")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn("productividad.csv", response["Content-Disposition"])

    def test_exportacion_csv_neutraliza_formulas_en_textos(self):
        from .views import _celda_csv_segura

        for peligroso in ("=SUMA(A1)", "+1", "-1", "@cmd", "\tx", "\rx"):
            self.assertEqual(_celda_csv_segura(peligroso), f"'{peligroso}")
        self.assertEqual(_celda_csv_segura("Tomate"), "Tomate")
        self.assertEqual(_celda_csv_segura(10), 10)

    def test_siembras_activas_se_filtran_por_ubicacion_o_cultivo(self):
        self.client.force_login(self.usuario)
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        otro_predio = crear_predio(self.supervisor, "Predio Sur", 100)
        otro_sector = crear_sector(self.supervisor, otro_predio, "Sector B", 50)
        otro_lote = crear_lote(self.supervisor, otro_sector, "Lote 2", 25)
        otro_cultivo = Cultivo.objects.create(nombre="Cultivo de prueba para filtro")
        UnidadPermitida.objects.get_or_create(
            cultivo=otro_cultivo,
            unidad_medida=self.unidad_siembra,
            etapa=UnidadPermitida.Etapa.SIEMBRA,
        )
        otra_siembra = registrar_siembra(
            self.usuario,
            otro_lote,
            otro_cultivo,
            self.unidad_siembra,
            10,
            "2026-01-02",
        )

        por_ubicacion = self.client.get(
            reverse("produccion:siembras_activas"),
            {"predio": self.predio.pk, "sector": self.sector.pk},
        )
        por_cultivo = self.client.get(
            reverse("produccion:siembras_activas"),
            {"cultivo": self.cultivo.pk},
        )

        self.assertEqual(por_ubicacion.status_code, 200)
        self.assertContains(por_ubicacion, "Filtrar por predio")
        self.assertContains(por_ubicacion, "Filtrar por cultivo")
        self.assertContains(por_ubicacion, "Quitar filtros")
        self.assertContains(por_ubicacion, 'aria-hidden="true"')
        self.assertContains(por_ubicacion, 'data-sector-filter')
        self.assertContains(
            por_ubicacion,
            f'data-predio-id="{self.predio.pk}"',
        )
        self.assertContains(
            por_ubicacion,
            "produccion/filtro_siembras_activas.js",
        )
        self.assertEqual(
            list(por_ubicacion.context["siembras"]),
            [siembra],
        )
        self.assertTrue(por_ubicacion.context["filtros_aplicados"])
        self.assertEqual(por_cultivo.status_code, 200)
        self.assertEqual(list(por_cultivo.context["siembras"]), [siembra])
        self.assertNotIn(
            otra_siembra,
            list(por_cultivo.context["siembras"]),
        )

    def test_filtro_de_siembras_rechaza_sector_de_otro_predio(self):
        self.client.force_login(self.usuario)
        otro_predio = crear_predio(self.supervisor, "Predio Sur", 100)
        otro_sector = crear_sector(self.supervisor, otro_predio, "Sector B", 50)

        response = self.client.get(
            reverse("produccion:siembras_activas"),
            {"predio": self.predio.pk, "sector": otro_sector.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["filter_form"].errors)
        self.assertFalse(response.context["filtros_aplicados"])
        self.assertContains(response, "no pertenece al predio seleccionado")

    def test_formulario_cosecha_carga_acceso_rapido_a_fecha(self):
        self.client.force_login(self.usuario)
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        response = self.client.get(reverse("produccion:nueva_cosecha"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'type="date"')
        self.assertContains(response, "Resumen de cosecha")
        self.assertContains(response, "Confirmar cosecha")
        self.assertContains(response, "produccion/registro_cosecha.js")
        self.assertContains(response, 'class="data-form__row data-form__row--split"')
        orden_campos = [
            response.content.index(b'for="id_siembra"'),
            response.content.index(b'for="id_cantidad_cosechada"'),
            response.content.index(b'for="id_unidad_medida"'),
            response.content.index(b'for="id_fecha_cosecha"'),
        ]
        self.assertEqual(orden_campos, sorted(orden_campos))
        self.assertEqual(
            list(response.context["form"].fields),
            ["siembra", "cantidad_cosechada", "unidad_medida", "fecha_cosecha"],
        )
        self.assertContains(response, "/static/predios/js/site.js")

    def test_historial_se_presenta_como_historial_productivo(self):
        self.client.force_login(self.usuario)

        response = self.client.get(reverse("produccion:historial"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<h1>Historial productivo</h1>", html=True)
        self.assertEqual(response.content.count(b"Historial productivo"), 3)
        self.assertNotContains(response, "Historial de Trazabilidad")
        self.assertNotContains(response, "Trazabilidad</a>")

    def test_auditoria_muestra_etiquetas_de_siembra_y_cosecha(self):
        self.client.force_login(self.usuario)
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        confirmar_siembra(self.usuario, siembra)
        registrar_cosecha(
            self.usuario,
            siembra,
            self.unidad_cosecha,
            5,
            "2026-02-01",
        )

        response = self.client.get(reverse("auditoria:lista"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "badge--event-siembra")
        self.assertContains(response, "badge--event-cosecha")

    def test_registrar_siembra_guarda_su_id_en_auditoria(self):
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            accion="CREAR",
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
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        confirmar_siembra(self.usuario, siembra)
        cosecha = registrar_cosecha(
            self.usuario,
            siembra,
            self.unidad_cosecha,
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

        predio = crear_predio(self.supervisor, nombre_predio, 100)
        sector = crear_sector(self.supervisor, predio, nombre_sector, 50)
        lote = crear_lote(self.supervisor, sector, nombre_lote, 25)
        cultivo = Cultivo.objects.create(nombre=nombre_cultivo)
        UnidadPermitida.objects.create(
            cultivo=cultivo,
            unidad_medida=self.unidad_siembra,
            etapa=UnidadPermitida.Etapa.SIEMBRA,
        )
        siembra = registrar_siembra(
            self.usuario,
            lote,
            cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )

        auditoria = Auditoria.objects.get(
            usuario=self.usuario,
            accion="CREAR",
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
            rut="88765432-8",
        )
        administrador.groups.add(Group.objects.get(name="Administrador"))
        cultivo = crear_cultivo(administrador, "Cultivo de prueba")
        unidad = crear_unidad_medida(administrador, "saco")

        actualizar_cultivo(administrador, cultivo, "Cultivo actualizado")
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
            "Cultivo actualizado",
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
            self.unidad_siembra,
            10,
            "2026-01-01",
        )

        actualizar_siembra(
            self.usuario,
            siembra,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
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
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        confirmar_siembra(self.usuario, siembra)
        cosecha = registrar_cosecha(
            self.usuario,
            siembra,
            self.unidad_cosecha,
            5,
            "2026-02-01",
        )

        actualizar_cosecha(
            self.usuario,
            cosecha,
            siembra,
            self.unidad_cosecha,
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

    def test_siembra_rechaza_unidad_no_permitida_para_el_cultivo(self):
        with self.assertRaises(ValidationError):
            siembra = registrar_siembra(
                self.usuario,
                self.lote,
                self.cultivo,
                self.unidad_cosecha,
                10,
                "2026-01-01",
            )

        self.assertFalse(Siembra.objects.filter(lote=self.lote).exists())

    def test_papa_rechaza_unidad_cabeza(self):
        papa = Cultivo.objects.get(nombre="Papa")
        unidad_cabeza = UnidadMedida.objects.get(nombre="Unidad (cabeza)")

        with self.assertRaises(ValidationError):
            registrar_siembra(
                self.usuario,
                self.lote,
                papa,
                unidad_cabeza,
                10,
                "2026-01-01",
            )

        self.assertFalse(Siembra.objects.filter(lote=self.lote).exists())

    def test_cosecha_rechaza_unidad_permitida_solo_para_siembra(self):
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        with self.assertRaises(ValidationError):
            registrar_cosecha(
                self.usuario,
                siembra,
                self.unidad_siembra,
                5,
                "2026-02-01",
            )

        self.assertFalse(Cosecha.objects.filter(siembra=siembra).exists())

    def test_cultivo_sin_unidades_de_siembra_no_admite_siembra(self):
        cultivo_sin_matriz = Cultivo.objects.create(nombre="Cultivo sin matriz")

        with self.assertRaises(ValidationError):
            registrar_siembra(
                self.usuario,
                self.lote,
                cultivo_sin_matriz,
                self.unidad_siembra,
                10,
                "2026-01-01",
            )

        self.assertFalse(Siembra.objects.filter(lote=self.lote).exists())

    def test_unidades_de_siembra_especificas_estan_disponibles(self):
        unidad_densidad = UnidadMedida.objects.get(
            nombre="Plantas por metro cuadrado (plantas/m²)"
        )
        for nombre in ("Cerezas", "Uva de mesa y vino"):
            cultivo = Cultivo.objects.get(nombre=nombre)
            form = SiembraForm(data={"cultivo": cultivo.pk})
            self.assertEqual(
                list(
                    form.fields["unidad_medida"].queryset.values_list(
                        "nombre", flat=True
                    )
                ),
                [unidad_densidad.nombre],
            )

        for nombre in ("Choclo", "Trigo", "Maíz", "Avena"):
            cultivo = Cultivo.objects.get(nombre=nombre)
            form = SiembraForm(data={"cultivo": cultivo.pk})
            self.assertEqual(
                set(
                    form.fields["unidad_medida"].queryset.values_list(
                        "nombre", flat=True
                    )
                ),
                {"Gramos (g) de semilla", "Kilogramos (kg)"},
            )

    def test_cultivos_compuestos_se_separan_conservando_sus_unidades(self):
        asociaciones = {
            "Brócoli": {
                "siembra": {"Gramos (g) de semilla", "Plantín (unidad)"},
                "cosecha": {"Unidad (cabeza)"},
            },
            "Coliflor": {
                "siembra": {"Gramos (g) de semilla", "Plantín (unidad)"},
                "cosecha": {"Unidad (cabeza)"},
            },
            "Trigo": {
                "siembra": {"Gramos (g) de semilla", "Kilogramos (kg)"},
                "cosecha": {"Quintales (qq)", "Toneladas (t)"},
            },
            "Maíz": {
                "siembra": {"Gramos (g) de semilla", "Kilogramos (kg)"},
                "cosecha": {"Quintales (qq)", "Toneladas (t)"},
            },
            "Avena": {
                "siembra": {"Gramos (g) de semilla", "Kilogramos (kg)"},
                "cosecha": {"Quintales (qq)", "Toneladas (t)"},
            },
            "Poroto tórtola": {
                "siembra": {"Gramos (g) de semilla"},
                "cosecha": {"Kilogramos (kg)"},
            },
            "Poroto verde": {
                "siembra": {"Gramos (g) de semilla"},
                "cosecha": {"Kilogramos (kg)"},
            },
        }

        self.assertFalse(
            Cultivo.objects.filter(
                nombre__in=(
                    "Brócoli y coliflor",
                    "Trigo, maíz y avena",
                    "Porotos (y poroto metro)",
                )
            ).exists()
        )

        for nombre, unidades_por_etapa in asociaciones.items():
            cultivo = Cultivo.objects.get(nombre=nombre)
            for etapa, unidades_esperadas in unidades_por_etapa.items():
                with self.subTest(cultivo=nombre, etapa=etapa):
                    unidades_actuales = set(
                        cultivo.unidades_permitidas.filter(etapa=etapa)
                        .values_list("unidad_medida__nombre", flat=True)
                    )
                    self.assertEqual(unidades_actuales, unidades_esperadas)

    def test_cerezas_acepta_la_nueva_unidad_de_densidad(self):
        cultivo = Cultivo.objects.get(nombre="Cerezas")
        unidad = UnidadMedida.objects.get(
            nombre="Plantas por metro cuadrado (plantas/m²)"
        )

        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            cultivo,
            unidad,
            10,
            "2026-01-01",
        )

        self.assertEqual(siembra.unidad_medida, unidad)

    def test_formulario_siembra_filtra_unidades_segun_cultivo(self):
        form = SiembraForm(data={"cultivo": self.cultivo.pk})

        self.assertTrue(
            form.fields["unidad_medida"].queryset.filter(
                pk=self.unidad_siembra.pk
            ).exists()
        )
        self.assertFalse(
            form.fields["unidad_medida"].queryset.filter(
                pk=self.unidad_cosecha.pk
            ).exists()
        )

    def test_formulario_no_ofrece_unidad_cabeza_para_papa(self):
        papa = Cultivo.objects.get(nombre="Papa")
        unidad_cabeza = UnidadMedida.objects.get(nombre="Unidad (cabeza)")
        unidad_kg = UnidadMedida.objects.get(nombre="Kilogramos (kg)")
        form = SiembraForm(data={"cultivo": papa.pk})

        self.assertFalse(
            form.fields["unidad_medida"].queryset.filter(
                pk=unidad_cabeza.pk
            ).exists()
        )
        self.assertTrue(
            form.fields["unidad_medida"].queryset.filter(pk=unidad_kg.pk).exists()
        )
        self.assertIn(
            f'data-cultivos="{papa.pk}"',
            str(form["unidad_medida"]),
        )
        self.assertIn(
            "produccion/admin/unidades_por_contexto.js",
            form.media._js,
        )

    def test_formulario_cosecha_filtra_unidades_segun_siembra(self):
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        confirmar_siembra(self.usuario, siembra)
        form = CosechaForm(data={"siembra": siembra.pk})

        self.assertTrue(
            form.fields["unidad_medida"].queryset.filter(
                pk=self.unidad_cosecha.pk
            ).exists()
        )
        self.assertFalse(
            form.fields["unidad_medida"].queryset.filter(
                pk=self.unidad_siembra.pk
            ).exists()
        )
        self.assertIn(
            f'data-cultivo="{self.cultivo.pk}"',
            str(form["siembra"]),
        )

    def test_formularios_web_cargan_filtros_de_unidades_dependientes(self):
        siembra_form = SiembraRegistroForm()
        self.assertIn(
            str(self.cultivo.pk),
            str(siembra_form["unidad_medida"]),
        )
        self.assertIn(
            "produccion/admin/unidades_por_contexto.js",
            siembra_form.media._js,
        )

        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        confirmar_siembra(self.usuario, siembra)
        cosecha_form = CosechaRegistroForm()
        self.assertIn(
            f'data-cultivo="{self.cultivo.pk}"',
            str(cosecha_form["siembra"]),
        )
        self.assertIn(
            str(self.cultivo.pk),
            str(cosecha_form["unidad_medida"]),
        )
        self.assertIn(
            "produccion/admin/unidades_por_contexto.js",
            cosecha_form.media._js,
        )

    def test_editar_cosecha_mantiene_disponible_su_siembra_actual(self):
        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        confirmar_siembra(self.usuario, siembra)
        cosecha = registrar_cosecha(
            self.usuario,
            siembra,
            self.unidad_cosecha,
            5,
            "2026-02-01",
        )

        form = CosechaRegistroForm(instance=cosecha)

        self.assertTrue(
            form.fields["siembra"].queryset.filter(pk=siembra.pk).exists()
        )

    def test_admin_carga_el_filtro_dependiente_en_siembra_y_cosecha(self):
        self.usuario.is_staff = True
        self.usuario.is_superuser = True
        self.usuario.save()
        self.client.force_login(self.usuario)

        response = self.client.get(reverse("admin:produccion_siembra_add"))
        self.assertContains(
            response,
            "produccion/admin/unidades_por_contexto.js",
        )
        self.assertContains(response, "predios/js/site.js")
        self.assertContains(response, "vDateField")
        self.assertContains(response, "data-cultivos=")

        siembra = registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        confirmar_siembra(self.usuario, siembra)
        response = self.client.get(reverse("admin:produccion_cosecha_add"))
        self.assertContains(
            response,
            "produccion/admin/unidades_por_contexto.js",
        )
        self.assertContains(response, "predios/js/site.js")
        self.assertContains(response, "vDateField")
        self.assertContains(response, f'data-cultivo="{self.cultivo.pk}"')
