from django.contrib import admin

from .forms import LoteForm, PredioForm, SectorForm
from .models import Predio, Sector, Lote


class SurfaceUnitAdmin(admin.ModelAdmin):
    class Media:
        js = ("predios/js/surface-units.js",)


@admin.register(Predio)
class PredioAdmin(SurfaceUnitAdmin):
    form = PredioForm


@admin.register(Sector)
class SectorAdmin(SurfaceUnitAdmin):
    form = SectorForm


@admin.register(Lote)
class LoteAdmin(SurfaceUnitAdmin):
    form = LoteForm
