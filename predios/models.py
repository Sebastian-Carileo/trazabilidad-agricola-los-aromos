from django.db import models
from django.core.exceptions import ValidationError
from django.db.models import Sum


class Predio(models.Model):

    nombre = models.CharField(max_length=100)

    superficie_total = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Predio"
        verbose_name_plural = "Predios"
        permissions = [
            ("desactivar_predio", "Puede desactivar predios"),
            ("activar_predio", "Puede activar predios"),
        ]

    def __str__(self):
        return self.nombre

    def clean(self):
        if self.superficie_total is not None and self.superficie_total <= 0:
            raise ValidationError("La superficie total del predio debe ser mayor a 0.")

    def save(self, *args, **kwargs):

        self.full_clean()

        super().save(*args, **kwargs)


class Sector(models.Model):

    predio = models.ForeignKey(Predio, on_delete=models.CASCADE)

    nombre = models.CharField(max_length=100)

    superficie = models.DecimalField(max_digits=12, decimal_places=2)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Sector"
        verbose_name_plural = "Sectores"
        permissions = [
            ("desactivar_sector", "Puede desactivar sectores"),
            ("activar_sector", "Puede activar sectores"),
        ]

    def __str__(self):
        return f"{self.predio.nombre} - {self.nombre}"

    def clean(self):
        if self.superficie is not None and self.superficie <= 0:
            raise ValidationError("La superficie del sector debe ser mayor a 0.")

        if self.predio_id is None or self.superficie is None:
            return

        predio = Predio.objects.filter(pk=self.predio_id).first()
        if predio is None:
            return

        superficie_ocupada = (
            Sector.objects.filter(predio_id=self.predio_id)
            .exclude(pk=self.pk)
            .aggregate(total=Sum("superficie"))["total"]
            or 0
        )

        superficie_disponible = predio.superficie_total - superficie_ocupada
        if superficie_disponible <= 0:
            raise ValidationError("Toda la superficie se encuentra en uso.")

        if self.superficie > superficie_disponible:
            raise ValidationError(
                "La suma de superficies de los sectores no puede superar la superficie total del predio."
            )

    def save(self, *args, **kwargs):

        self.full_clean()

        super().save(*args, **kwargs)


class Lote(models.Model):

    sector = models.ForeignKey(Sector, on_delete=models.CASCADE)

    nombre = models.CharField(max_length=100)

    superficie = models.DecimalField(max_digits=12, decimal_places=2)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "Lote"
        verbose_name_plural = "Lotes"
        permissions = [
            ("desactivar_lote", "Puede desactivar lotes"),
            ("activar_lote", "Puede activar lotes"),
        ]

    def __str__(self):
        return (
            f"{self.sector.predio.nombre}"
            f" / {self.sector.nombre}"
            f" / {self.nombre}"
        )

    def clean(self):
        if self.superficie is not None and self.superficie <= 0:
            raise ValidationError("La superficie del lote debe ser mayor a 0.")

        if self.sector_id is None or self.superficie is None:
            return

        sector = Sector.objects.filter(pk=self.sector_id).first()
        if sector is None:
            return

        superficie_ocupada = (
            Lote.objects.filter(sector_id=self.sector_id)
            .exclude(pk=self.pk)
            .aggregate(total=Sum("superficie"))["total"]
            or 0
        )

        superficie_disponible = sector.superficie - superficie_ocupada
        if superficie_disponible <= 0:
            raise ValidationError("Toda la superficie se encuentra en uso.")

        if self.superficie > superficie_disponible:
            raise ValidationError(
                "La suma de superficies de los lotes no puede superar la superficie total del sector."
            )

    def save(self, *args, **kwargs):

        self.full_clean()

        super().save(*args, **kwargs)
