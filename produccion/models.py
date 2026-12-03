from django.db import models

from usuarios.models import Usuario
from predios.models import Lote


class UnidadMedida(models.Model):

    nombre = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name = "Unidad de medida"
        verbose_name_plural = "Unidades de medida"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Cultivo(models.Model):

    nombre = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name = "Cultivo"
        verbose_name_plural = "Cultivos"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Siembra(models.Model):

    lote = models.ForeignKey(Lote, on_delete=models.PROTECT)

    usuario = models.ForeignKey(Usuario, on_delete=models.PROTECT)

    cultivo = models.ForeignKey(Cultivo, on_delete=models.PROTECT)

    unidad_medida = models.ForeignKey(UnidadMedida, on_delete=models.PROTECT)

    fecha_siembra = models.DateField()

    cantidad_sembrada = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = "Siembra"
        verbose_name_plural = "Siembras"
        ordering = ["-fecha_siembra"]

    def __str__(self):
        return (
            f"{self.cultivo.nombre} | " f"{self.lote.nombre} | " f"{self.fecha_siembra}"
        )


class Cosecha(models.Model):

    siembra = models.OneToOneField(Siembra, on_delete=models.PROTECT)

    usuario = models.ForeignKey(Usuario, on_delete=models.PROTECT)

    unidad_medida = models.ForeignKey(UnidadMedida, on_delete=models.PROTECT)

    fecha_cosecha = models.DateField()

    cantidad_cosechada = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = "Cosecha"
        verbose_name_plural = "Cosechas"
        ordering = ["-fecha_cosecha"]

    def __str__(self):
        return f"{self.siembra.cultivo.nombre} | " f"{self.fecha_cosecha}"
