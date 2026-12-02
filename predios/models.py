from django.db import models


class Predio(models.Model):

    nombre = models.CharField(max_length=100)

    superficie_total = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Predio"
        verbose_name_plural = "Predios"

    def __str__(self):
        return self.nombre


class Sector(models.Model):

    predio = models.ForeignKey(Predio, on_delete=models.CASCADE)

    nombre = models.CharField(max_length=100)

    superficie = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Sector"
        verbose_name_plural = "Sectores"

    def __str__(self):
        return f"{self.predio.nombre} - {self.nombre}"


class Lote(models.Model):

    sector = models.ForeignKey(Sector, on_delete=models.CASCADE)

    nombre = models.CharField(max_length=100)

    superficie = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Lote"
        verbose_name_plural = "Lotes"

    def __str__(self):
        return f"{self.sector.predio.nombre} / {self.sector.nombre} / {self.nombre}"
