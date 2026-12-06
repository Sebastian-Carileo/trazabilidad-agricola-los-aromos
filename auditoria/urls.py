from django.urls import path

from . import views


app_name = "auditoria"

urlpatterns = [
    path("auditoria/", views.lista_auditoria_view, name="lista"),
    path("auditoria/<int:auditoria_id>/", views.detalle_auditoria_view, name="detalle"),
    path("auditoria/eventos/", views.consultar_auditoria_view, name="eventos"),
]
