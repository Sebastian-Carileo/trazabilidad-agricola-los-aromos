from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import UsuarioAdminAddForm, UsuarioAdminForm
from .models import Usuario
from .services import asignar_rol


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    form = UsuarioAdminForm
    add_form = UsuarioAdminAddForm
    fieldsets = UserAdmin.fieldsets + ((None, {"fields": ("rut",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            None,
            {
                "fields": (
                    "rut",
                    "first_name",
                    "last_name",
                    "email",
                    "nombre_rol",
                )
            },
        ),
    )
    list_display = ("__str__",)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change:
            asignar_rol(request.user, obj, form.cleaned_data["nombre_rol"])
