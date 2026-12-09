from django.urls import path

from . import views


app_name = "predios"

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("predios/", views.lista_predios_view, name="lista_predios"),
    path("predios/nuevo/", views.crear_predio_view, name="nuevo_predio"),
    path("sectores/nuevo/", views.crear_sector_view, name="nuevo_sector"),
    path(
        "predios/sectores-disponibles/",
        views.sectores_por_predio_view,
        name="sectores_por_predio",
    ),
    path("lotes/nuevo/", views.crear_lote_view, name="nuevo_lote"),
    path("predios/<int:predio_id>/editar/", views.editar_predio_view, name="editar_predio"),
    path("sectores/<int:sector_id>/editar/", views.editar_sector_view, name="editar_sector"),
    path("lotes/<int:lote_id>/editar/", views.editar_lote_view, name="editar_lote"),
]
