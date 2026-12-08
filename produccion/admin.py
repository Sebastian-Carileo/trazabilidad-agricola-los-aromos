from django.contrib import admin

from .forms import CosechaForm, SiembraForm
from .models import Cosecha, Cultivo, Siembra, UnidadMedida, UnidadPermitida


class UnidadPermitidaInline(admin.TabularInline):
    model = UnidadPermitida
    extra = 0


@admin.register(Cultivo)
class CultivoAdmin(admin.ModelAdmin):
    inlines = [UnidadPermitidaInline]


admin.site.register(UnidadMedida)
admin.site.register(UnidadPermitida)


@admin.register(Siembra)
class SiembraAdmin(admin.ModelAdmin):
    form = SiembraForm

    class Media:
        js = ("predios/js/site.js",)


@admin.register(Cosecha)
class CosechaAdmin(admin.ModelAdmin):
    form = CosechaForm

    class Media:
        js = ("predios/js/site.js",)
