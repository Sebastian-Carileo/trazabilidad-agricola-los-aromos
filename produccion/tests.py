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
        self.cultivo = Cultivo.objects.get(nombre="Tomate")
        self.unidad_siembra = UnidadMedida.objects.get(nombre="Plantín (unidad)")
        self.unidad_cosecha = UnidadMedida.objects.get(nombre="Kilogramos (kg)")

    def test_formulario_siembra_conserva_campos_y_estilos_de_unidades(self):
        self.client.force_login(self.usuario)

        response = self.client.get(reverse("produccion:nueva_siembra"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Registro confiable")
        self.assertContains(response, 'name="lote"')
        self.assertContains(response, 'name="cultivo"')
        self.assertContains(response, "unidades_por_contexto.js")
        self.assertContains(response, 'type="date"')
        self.assertContains(response, "/static/predios/js/site.js")

    def test_formulario_cosecha_carga_acceso_rapido_a_fecha(self):
        self.client.force_login(self.usuario)
        registrar_siembra(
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

        predio = crear_predio(self.usuario, nombre_predio, 100)
        sector = crear_sector(self.usuario, predio, nombre_sector, 50)
        lote = crear_lote(self.usuario, sector, nombre_lote, 25)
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
            registrar_siembra(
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

        registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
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

        registrar_siembra(
            self.usuario,
            self.lote,
            self.cultivo,
            self.unidad_siembra,
            10,
            "2026-01-01",
        )
        response = self.client.get(reverse("admin:produccion_cosecha_add"))
        self.assertContains(
            response,
            "produccion/admin/unidades_por_contexto.js",
        )
        self.assertContains(response, "predios/js/site.js")
        self.assertContains(response, "vDateField")
        self.assertContains(response, f'data-cultivo="{self.cultivo.pk}"')
