from django.urls import path

from . import views


app_name = "predios"

urlpatterns = [
    path("predios/nuevo/", views.crear_predio_view, name="nuevo_predio"),
    path("sectores/nuevo/", views.crear_sector_view, name="nuevo_sector"),
    path("lotes/nuevo/", views.crear_lote_view, name="nuevo_lote"),
]
