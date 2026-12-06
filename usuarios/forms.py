from django import forms
from django.contrib.auth.models import Group

from .models import Usuario
from .rbac import ROLE_PERMISSIONS


class UsuarioCrearForm(forms.ModelForm):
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


class UsuarioActualizarForm(forms.ModelForm):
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
