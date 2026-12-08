from django.urls import path

from . import views


app_name = "produccion"

urlpatterns = [
    path("produccion/historial/", views.historial_productivo_view, name="historial"),
    path("produccion/siembras/nueva/", views.nueva_siembra_view, name="nueva_siembra"),
    path("produccion/siembras/activas/", views.siembras_activas_view, name="siembras_activas"),
    path("produccion/siembras/nueva/registrar/", views.registrar_siembra_view, name="registrar_siembra"),
    path("produccion/siembras/<int:siembra_id>/confirmar/", views.confirmar_siembra_view, name="confirmar_siembra"),
    path("produccion/api/sectores/", views.sectores_por_predio_view, name="sectores_por_predio"),
    path("produccion/api/lotes/", views.lotes_por_sector_view, name="lotes_por_sector"),
    path("produccion/cosechas/nueva/", views.registrar_cosecha_view, name="nueva_cosecha"),
    path("produccion/siembras/<int:siembra_id>/editar/", views.editar_siembra_view, name="editar_siembra"),
    path("produccion/cosechas/<int:cosecha_id>/editar/", views.editar_cosecha_view, name="editar_cosecha"),
    path("produccion/siembras/<int:siembra_id>/", views.detalle_siembra_view, name="detalle_siembra"),
    path("produccion/cultivos/", views.gestionar_cultivos_view, name="cultivos"),
    path("produccion/unidades/", views.gestionar_unidades_view, name="unidades"),
    path("produccion/cultivos/<int:cultivo_id>/editar/", views.editar_cultivo_view, name="editar_cultivo"),
    path("produccion/unidades/<int:unidad_id>/editar/", views.editar_unidad_view, name="editar_unidad"),
    path("produccion/exportar/", views.exportar_productividad_view, name="exportar"),
]
