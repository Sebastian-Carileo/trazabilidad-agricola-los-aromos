from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import Group

from .models import Usuario
from .rbac import ROLE_PERMISSIONS
from .validators import normalizar_nombre, normalizar_rut, validar_nombre, validar_rut


class AccesoForm(AuthenticationForm):
    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Usuario o correo y contraseña incorrectos.",
        "inactive": "Esta cuenta está inactiva.",
    }

    username = forms.CharField(
        label="Usuario o correo",
        max_length=254,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "username",
                "autofocus": True,
                "placeholder": "Ingresa tu usuario o correo",
            }
        ),
    )
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "current-password",
                "placeholder": "Ingresa tu contraseña",
            }
        ),
    )

    def clean(self):
        identificador = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")

        if identificador and password:
            usuario = authenticate(
                self.request,
                username=identificador,
                password=password,
            )
            if usuario is None:
                coincidencias = list(
                    get_user_model()
                    ._default_manager.filter(email__iexact=identificador)[:2]
                )
                if len(coincidencias) == 1:
                    usuario = authenticate(
                        self.request,
                        username=coincidencias[0].get_username(),
                        password=password,
                    )

            if usuario is None:
                raise forms.ValidationError(
                    self.error_messages["invalid_login"],
                    code="invalid_login",
                )

            self.confirm_login_allowed(usuario)
            self.user_cache = usuario

        return self.cleaned_data


class UsuarioNombreRutMixin:
    def clean_rut(self):
        rut = normalizar_rut(self.cleaned_data["rut"])
        validar_rut(rut)
        return rut

    def clean_first_name(self):
        nombre = normalizar_nombre(self.cleaned_data.get("first_name", ""))
        validar_nombre(nombre)
        return nombre

    def clean_last_name(self):
        apellido = normalizar_nombre(self.cleaned_data.get("last_name", ""))
        validar_nombre(apellido)
        return apellido


class UsuarioAdminForm(UsuarioNombreRutMixin, forms.ModelForm):
    class Meta:
        model = Usuario
        fields = "__all__"


class UsuarioCrearForm(UsuarioNombreRutMixin, forms.ModelForm):
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput,
        strip=False,
    )
    password_confirmacion = forms.CharField(
        label="Confirmar contraseña",
        widget=forms.PasswordInput,
        strip=False,
    )

    class Meta:
        model = Usuario
        fields = ["username", "rut", "first_name", "last_name", "email"]
        labels = {
            "username": "Nombre de usuario",
            "rut": "RUT",
            "first_name": "Nombre",
            "last_name": "Apellido",
            "email": "Correo electrónico",
        }

    def clean_password_confirmacion(self):
        password = self.cleaned_data.get("password")
        confirmacion = self.cleaned_data.get("password_confirmacion")
        if password and confirmacion and password != confirmacion:
            raise forms.ValidationError("Las contraseñas no coinciden.")
        return confirmacion


class UsuarioActualizarForm(UsuarioNombreRutMixin, forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ["username", "rut", "first_name", "last_name", "email"]
        labels = {
            "username": "Nombre de usuario",
            "rut": "RUT",
            "first_name": "Nombre",
            "last_name": "Apellido",
            "email": "Correo electrónico",
        }


class CambiarContrasenaForm(forms.Form):
    contrasena_nueva = forms.CharField(
        label="Nueva contraseña",
        widget=forms.PasswordInput,
        strip=False,
    )
    confirmacion = forms.CharField(
        label="Confirmar contraseña",
        widget=forms.PasswordInput,
        strip=False,
    )

    def clean_confirmacion(self):
        contrasena = self.cleaned_data.get("contrasena_nueva")
        confirmacion = self.cleaned_data.get("confirmacion")
        if contrasena and confirmacion and contrasena != confirmacion:
            raise forms.ValidationError("Las contraseñas no coinciden.")
        return confirmacion


class AsignarRolForm(forms.Form):
    nombre_rol = forms.ChoiceField(
        label="Rol",
        choices=[(nombre, nombre) for nombre in ROLE_PERMISSIONS],
    )


class ReasignarRolForm(AsignarRolForm):
    contrasena = forms.CharField(
        label="Confirma tu contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"autocomplete": "current-password"},
        ),
    )

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.actor = actor

    def clean_contrasena(self):
        contrasena = self.cleaned_data["contrasena"]
        if not self.actor.check_password(contrasena):
            raise forms.ValidationError(
                "La contraseña ingresada es incorrecta.",
                code="invalid_password",
            )
        return contrasena
