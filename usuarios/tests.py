from django.contrib import admin
from django.contrib.auth.models import AnonymousUser, Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.db import transaction
from django.test import RequestFactory, TestCase
from django.urls import reverse

from auditoria.models import Auditoria

from .forms import ReasignarRolForm, UsuarioCrearForm
from .models import Usuario
from .services import (
    activar_usuario,
    asignar_rol,
    actualizar_usuario,
    cambiar_contrasena,
    crear_usuario,
    desactivar_usuario,
    quitar_rol,
    reasignar_rol,
)


class UsuarioCreationCommandTests(TestCase):
    def test_createsuperuser_incluye_rut_entre_los_campos_requeridos(self):
        call_command(
            "createsuperuser",
            username="superuser-command",
            email="superuser@example.com",
            rut="30000000-2",
            interactive=False,
            verbosity=0,
        )

        usuario = Usuario.objects.get(username="superuser-command")
        self.assertEqual(usuario.rut, "30.000.000-2")
        self.assertTrue(usuario.is_superuser)


class UsuarioAuditTests(TestCase):
    def setUp(self):
        self.actor = Usuario.objects.create_user(
            username="actor",
            password="Actor-password-2026!",
            rut="10000000-8",
        )
        self.actor.groups.add(Group.objects.get(name="Administrador"))
        self.usuario = Usuario.objects.create_user(
            username="operario",
            password="Operario-password-2026!",
            rut="20000000-5",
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
        self.assertContains(response, "Reasignar rol")
        self.assertNotContains(response, "Asignar rol")
        self.assertContains(response, "logo-jacaranda.png")

    def test_crear_usuario_audita_sin_exponer_contrasena(self):
        password = "Cuenta-segura-2026!"

        usuario = crear_usuario(
            self.actor,
            username="nuevo",
            password=password,
            rut="30.000.000-2",
            first_name="  Nuevo   ",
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
        self.assertEqual(usuario.rut, "30.000.000-2")
        self.assertEqual(usuario.first_name, "Nuevo")
        self.assertNotIn(password, auditoria.valor_nuevo)

    def test_actualizar_usuario_registra_cambios_de_perfil(self):
        actualizar_usuario(
            self.actor,
            self.usuario,
            username="operario-nuevo",
            rut="20000000-5",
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

    def test_reasignar_rol_reemplaza_el_rol_y_audita_el_cambio(self):
        asignar_rol(self.actor, self.usuario, "Operario")

        reasignar_rol(self.actor, self.usuario, "Supervisor")

        self.assertEqual(
            list(self.usuario.groups.values_list("name", flat=True)),
            ["Supervisor"],
        )
        auditoria = Auditoria.objects.get(
            usuario=self.actor,
            accion="ASIGNAR_ROL",
            tipo_objeto="USUARIO",
            objeto_id=self.usuario.pk,
            valor_anterior="Operario",
            valor_nuevo="Supervisor",
        )
        self.assertIsNotNone(auditoria.pk)

    def test_lista_ofrece_asignar_rol_a_usuario_sin_rol(self):
        self.client.force_login(self.actor)

        response = self.client.get(reverse("usuarios:lista"))

        self.assertContains(
            response,
            reverse("usuarios:asignar_rol", args=[self.usuario.pk]),
        )
        self.assertContains(response, "Asignar rol")

    def test_vista_reasignar_rol_cambia_el_rol_del_usuario(self):
        self.usuario.groups.add(Group.objects.get(name="Operario"))
        self.client.force_login(self.actor)

        formulario = self.client.get(
            reverse("usuarios:reasignar_rol", args=[self.usuario.pk]),
        )
        self.assertContains(formulario, 'name="contrasena"')

        response = self.client.post(
            reverse("usuarios:reasignar_rol", args=[self.usuario.pk]),
            {
                "nombre_rol": "Supervisor",
                "contrasena": "Actor-password-2026!",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("usuarios:lista"))
        self.assertEqual(
            list(self.usuario.groups.values_list("name", flat=True)),
            ["Supervisor"],
        )

    def test_vista_reasignar_rol_rechaza_contrasena_incorrecta(self):
        self.usuario.groups.add(Group.objects.get(name="Operario"))
        self.client.force_login(self.actor)

        response = self.client.post(
            reverse("usuarios:reasignar_rol", args=[self.usuario.pk]),
            {"nombre_rol": "Supervisor", "contrasena": "incorrecta"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "La contraseña ingresada es incorrecta.")
        self.assertEqual(
            list(self.usuario.groups.values_list("name", flat=True)),
            ["Operario"],
        )
        self.assertFalse(
            Auditoria.objects.filter(
                usuario=self.actor,
                accion="ASIGNAR_ROL",
                tipo_objeto="USUARIO",
                objeto_id=self.usuario.pk,
            ).exists()
        )

    def test_formulario_reasignar_rol_comprueba_contrasena_actual(self):
        formulario = ReasignarRolForm(
            {"nombre_rol": "Supervisor", "contrasena": "incorrecta"},
            actor=self.actor,
        )

        self.assertFalse(formulario.is_valid())
        self.assertEqual(
            formulario.errors.as_data()["contrasena"][0].code,
            "invalid_password",
        )

    def test_superusuario_tecnico_no_aparece_ni_se_gestiona_en_la_app(self):
        tecnico = Usuario.objects.create_superuser(
            username="tecnico",
            password="Tecnico-password-2026!",
            rut="30000000-2",
        )
        self.client.force_login(self.actor)

        lista = self.client.get(reverse("usuarios:lista"))
        self.assertNotContains(lista, "tecnico")
        self.assertEqual(lista.context["total_usuarios"], 2)

        busqueda = self.client.get(reverse("usuarios:lista"), {"q": "tecnico"})
        self.assertNotContains(busqueda, 'href="/usuarios/%d/' % tecnico.pk)

        rutas = [
            ("usuarios:detalle", "get"),
            ("usuarios:editar", "get"),
            ("usuarios:contrasena", "get"),
            ("usuarios:desactivar", "post"),
            ("usuarios:activar", "post"),
            ("usuarios:asignar_rol", "get"),
            ("usuarios:reasignar_rol", "get"),
            ("usuarios:quitar_rol", "post"),
        ]
        for nombre, metodo in rutas:
            with self.subTest(ruta=nombre):
                respuesta = getattr(self.client, metodo)(
                    reverse(nombre, args=[tecnico.pk])
                )
                self.assertEqual(respuesta.status_code, 404)

    def test_formulario_normaliza_y_valida_nombre_y_rut(self):
        for rut in ("30.000.000-2", "30000000-2", "300000002"):
            with self.subTest(rut=rut):
                form = UsuarioCrearForm(
                    data={
                        "username": "usuario-normalizado",
                        "rut": rut,
                        "first_name": "  Ana   María ",
                        "last_name": "  O’Neil ",
                        "email": "",
                        "password": "Cuenta-segura-2026!",
                        "password_confirmacion": "Cuenta-segura-2026!",
                    }
                )

                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data["rut"], "30.000.000-2")
                self.assertEqual(form.cleaned_data["first_name"], "Ana María")
                self.assertEqual(form.cleaned_data["last_name"], "O’Neil")

    def test_formulario_rechaza_rut_o_nombre_invalidos(self):
        form = UsuarioCrearForm(
            data={
                "username": "usuario-invalido",
                "rut": "20000000-1",
                "first_name": "Ana3",
                "last_name": "Rojas",
                "email": "",
                "password": "Cuenta-segura-2026!",
                "password_confirmacion": "Cuenta-segura-2026!",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("rut", form.errors)
        self.assertIn("first_name", form.errors)

    def test_admin_normaliza_nombre_y_rut_y_rechaza_digitos_en_nombres(self):
        request = RequestFactory().get("/admin/usuarios/usuario/add/")
        request.user = AnonymousUser()
        form_class = admin.site._registry[Usuario].get_form(request)
        datos_base = {
            "password": "no-se-guarda-en-esta-prueba",
            "date_joined_0": "2026-12-08",
            "date_joined_1": "12:00:00",
            "rut": "30.000.000-2",
            "email": "",
        }

        form = form_class(
            data={
                **datos_base,
                "username": "admin-normalizado",
                "first_name": "  Ana   María ",
                "last_name": "  O’Neil ",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.instance.rut, "30.000.000-2")
        self.assertEqual(form.instance.first_name, "Ana María")
        self.assertEqual(form.instance.last_name, "O’Neil")

        form = form_class(
            data={
                **datos_base,
                "username": "admin-invalido",
                "first_name": "Ana2",
                "last_name": "Rojas3",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("first_name", form.errors)
        self.assertIn("last_name", form.errors)

        form = form_class(
            data={
                **datos_base,
                "username": "admin-rut-dv-invalido",
                "rut": "1111111-1",
                "first_name": "Ana",
                "last_name": "Rojas",
            }
        )

        self.assertFalse(form.is_valid())
        rut_errors = form.errors.as_data()["rut"]
        rut_error_codes = {error.code for error in rut_errors}
        self.assertIn("invalid_rut_checksum", rut_error_codes)
        self.assertNotIn("invalid_rut_format", rut_error_codes)

    def test_guardado_directo_normaliza_el_rut_incluso_con_update_fields(self):
        usuario = Usuario.objects.create_user(
            username="rut-guardado-directo",
            password="test-password",
            rut="300000002",
        )
        self.assertEqual(usuario.rut, "30.000.000-2")

        usuario.rut = "30000000-2"
        usuario.save(update_fields=["first_name"])
        usuario.refresh_from_db()

        self.assertEqual(usuario.rut, "30.000.000-2")

    def test_busqueda_por_rut_acepta_formatos_completos_y_parciales(self):
        self.client.force_login(self.actor)

        for consulta in ("10000000-8", "10.000.000-8", "100000008"):
            with self.subTest(consulta=consulta):
                response = self.client.get(
                    reverse("usuarios:lista"),
                    {"q": consulta},
                )

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "actor")

        respuesta_parcial = self.client.get(
            reverse("usuarios:lista"),
            {"q": "10000000"},
        )
        self.assertContains(respuesta_parcial, "actor")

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
        self.assertTrue(
            administrador.permissions.filter(
                codename="exportar_reporte_productividad"
            ).exists()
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
            rut="60000000-4",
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
