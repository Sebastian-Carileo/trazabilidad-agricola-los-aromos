from django.urls import path

from . import views


app_name = "usuarios"

urlpatterns = [
    path("usuarios/", views.lista_usuarios_view, name="lista"),
    path("usuarios/<int:usuario_id>/", views.detalle_usuario_view, name="detalle"),
    path("usuarios/nuevo/", views.crear_usuario_view, name="nuevo"),
    path("usuarios/<int:usuario_id>/editar/", views.actualizar_usuario_view, name="editar"),
    path("usuarios/<int:usuario_id>/contrasena/", views.cambiar_contrasena_view, name="contrasena"),
    path("usuarios/<int:usuario_id>/eliminar/", views.eliminar_usuario_view, name="eliminar"),
    path("usuarios/<int:usuario_id>/desactivar/", views.desactivar_usuario_view, name="desactivar"),
    path("usuarios/<int:usuario_id>/activar/", views.activar_usuario_view, name="activar"),
    path("usuarios/<int:usuario_id>/rol/", views.asignar_rol_view, name="asignar_rol"),
    path("usuarios/<int:usuario_id>/rol/reasignar/", views.reasignar_rol_view, name="reasignar_rol"),
    path("usuarios/<int:usuario_id>/rol/quitar/", views.quitar_rol_view, name="quitar_rol"),
]
