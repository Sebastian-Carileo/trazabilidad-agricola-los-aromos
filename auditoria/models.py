from django.db import models

from usuarios.models import Usuario

TIPOS_ACCION = [
    ("CREAR", "Crear"),
    ("EDITAR", "Editar"),
    ("DESACTIVAR", "Desactivar"),
    ("LOGIN", "Inicio de sesión"),
]


TIPOS_OBJETO = [
    ("USUARIO", "Usuario"),
    ("PREDIO", "Predio"),
    ("SECTOR", "Sector"),
    ("LOTE", "Lote"),
    ("SIEMBRA", "Siembra"),
    ("COSECHA", "Cosecha"),
]


class Auditoria(models.Model):

    usuario = models.ForeignKey(Usuario, on_delete=models.PROTECT)

    accion = models.CharField(max_length=20, choices=TIPOS_ACCION)

    tipo_objeto = models.CharField(max_length=20, choices=TIPOS_OBJETO)

    objeto_afectado = models.CharField(max_length=255)

    valor_anterior = models.TextField(blank=True, null=True)

    valor_nuevo = models.TextField(blank=True, null=True)

    fecha_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Auditoría"
        verbose_name_plural = "Auditorías"
        ordering = ["-fecha_hora"]

    def __str__(self):
        return f"{self.get_accion_display()} - " f"{self.objeto_afectado}"
