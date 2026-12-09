from django.db import models

from usuarios.models import Usuario

TIPOS_ACCION = [
    ("CREAR", "Crear"),
    ("EDITAR", "Editar"),
    ("DESACTIVAR", "Desactivar"),
    ("ELIMINAR", "Eliminar"),
    ("ACTIVAR", "Activar"),
    ("LOGIN", "Inicio de sesión"),
    ("LOGOUT", "Cierre de sesión"),
    ("LOGIN_FALLIDO", "Inicio de sesión fallido"),
    ("ASIGNAR_ROL", "Asignar rol"),
    ("QUITAR_ROL", "Quitar rol"),
    ("CONFIRMAR", "Confirmar"),
    ("ANULAR", "Anular"),
]


TIPOS_OBJETO = [
    ("USUARIO", "Usuario"),
    ("PREDIO", "Predio"),
    ("SECTOR", "Sector"),
    ("LOTE", "Lote"),
    ("SIEMBRA", "Siembra"),
    ("COSECHA", "Cosecha"),
    ("CULTIVO", "Cultivo"),
    ("UNIDAD_MEDIDA", "Unidad de medida"),
]


class Auditoria(models.Model):

    usuario = models.ForeignKey(Usuario, on_delete=models.PROTECT)

    accion = models.CharField(max_length=20, choices=TIPOS_ACCION)

    tipo_objeto = models.CharField(max_length=20, choices=TIPOS_OBJETO)

    objeto_afectado = models.CharField(max_length=512)

    objeto_id = models.PositiveBigIntegerField(null=True, blank=True)

    valor_anterior = models.TextField(blank=True, null=True)

    valor_nuevo = models.TextField(blank=True, null=True)

    fecha_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Auditoría"
        verbose_name_plural = "Auditorías"
        ordering = ["-fecha_hora"]

    def __str__(self):
        return f"{self.get_accion_display()} - " f"{self.objeto_afectado}"
