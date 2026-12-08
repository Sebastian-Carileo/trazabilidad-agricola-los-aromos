from django.contrib import admin

from .forms import UsuarioAdminForm
from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    form = UsuarioAdminForm
