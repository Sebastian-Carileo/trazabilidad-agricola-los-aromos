from django.db import models
from django.contrib.auth.models import AbstractUser


class Usuario(AbstractUser):

    rut = models.CharField("RUT", max_length=12, unique=True)

    class Meta:
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"
        ordering = ["first_name", "last_name"]
        permissions = [
            ("desactivar_usuario", "Puede desactivar usuarios"),
            ("activar_usuario", "Puede activar usuarios"),
            ("asignar_rol", "Puede asignar roles"),
            ("quitar_rol", "Puede quitar roles"),
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.rut})"

    @property
    def es_administrador(self):
        return self.groups.filter(name="Administrador").exists()

    @property
    def es_supervisor(self):
        return self.groups.filter(name="Supervisor").exists()

    @property
    def es_operario(self):
        return self.groups.filter(name="Operario").exists()

    @property
    def es_calidad(self):
        return self.groups.filter(name="Calidad").exists()
