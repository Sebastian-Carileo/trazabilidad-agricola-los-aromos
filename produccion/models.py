from django.db import models
from django.db.models import Q

from usuarios.models import Usuario
from predios.models import Lote
from django.core.exceptions import ValidationError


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


class UnidadPermitida(models.Model):
    class Etapa(models.TextChoices):
        SIEMBRA = "siembra", "Siembra"
        COSECHA = "cosecha", "Cosecha"

    cultivo = models.ForeignKey(
        Cultivo,
        on_delete=models.CASCADE,
        related_name="unidades_permitidas",
    )
    unidad_medida = models.ForeignKey(
        UnidadMedida,
        on_delete=models.CASCADE,
        related_name="cultivos_permitidos",
    )
    etapa = models.CharField(max_length=10, choices=Etapa.choices)

    class Meta:
        ordering = ["cultivo__nombre", "etapa", "unidad_medida__nombre"]
        verbose_name = "Unidad permitida por cultivo"
        verbose_name_plural = "Unidades permitidas por cultivo"
        constraints = [
            models.UniqueConstraint(
                fields=["cultivo", "unidad_medida", "etapa"],
                name="unique_crop_unit_stage",
            )
        ]

    def __str__(self):
        return (
            f"{self.cultivo.nombre} - {self.get_etapa_display()}: "
            f"{self.unidad_medida.nombre}"
        )


def _unidad_permitida(cultivo_id, unidad_medida_id, etapa):
    if not cultivo_id or not unidad_medida_id:
        return True

    return UnidadPermitida.objects.filter(
        cultivo_id=cultivo_id,
        unidad_medida_id=unidad_medida_id,
        etapa=etapa,
    ).exists()


class Siembra(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente de confirmación"
        CONFIRMADA = "CONFIRMADA", "Confirmada"
        ANULADA = "ANULADA", "Anulada"
        LEGACY = "LEGACY", "Registro previo al flujo de confirmación"

    lote = models.ForeignKey(Lote, on_delete=models.PROTECT)

    usuario = models.ForeignKey(Usuario, on_delete=models.PROTECT)

    estado = models.CharField(
        max_length=12,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )

    confirmada_por = models.ForeignKey(
        Usuario,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="siembras_confirmadas",
    )

    confirmada_en = models.DateTimeField(null=True, blank=True)

    cultivo = models.ForeignKey(Cultivo, on_delete=models.PROTECT)

    unidad_medida = models.ForeignKey(UnidadMedida, on_delete=models.PROTECT)

    fecha_siembra = models.DateField()

    cantidad_sembrada = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = "Siembra"
        verbose_name_plural = "Siembras"
        ordering = ["-fecha_siembra"]
        permissions = [
            ("view_historial_productivo", "Puede consultar el historial productivo"),
            (
                "exportar_reporte_productividad",
                "Puede exportar reportes de productividad",
            ),
            ("confirmar_siembra", "Puede confirmar siembras"),
            ("anular_siembra", "Puede anular siembras pendientes"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        estado="CONFIRMADA",
                        confirmada_por__isnull=False,
                        confirmada_en__isnull=False,
                    )
                    | Q(
                        estado__in=["PENDIENTE", "ANULADA", "LEGACY"],
                        confirmada_por__isnull=True,
                        confirmada_en__isnull=True,
                    )
                ),
                name="siembra_estado_confirmacion",
            ),
        ]

    def __str__(self):
        return (
            f"{self.cultivo.nombre} | " f"{self.lote.nombre} | " f"{self.fecha_siembra}"
        )

    @property
    def esta_activa(self):

        return self.estado != self.Estado.ANULADA and not hasattr(self, "cosecha")

    def clean(self):
        if (
            self.cantidad_sembrada is not None
            and self.cantidad_sembrada <= 0
        ):
            raise ValidationError("La cantidad sembrada debe ser mayor a 0.")

        if not _unidad_permitida(
            self.cultivo_id,
            self.unidad_medida_id,
            UnidadPermitida.Etapa.SIEMBRA,
        ):
            raise ValidationError(
                {
                    "unidad_medida": (
                        "La unidad seleccionada no está permitida para sembrar "
                        "este cultivo."
                    )
                }
            )

        if self.lote_id is None:
            return

        siembra_activa = (
            Siembra.objects.filter(lote_id=self.lote_id)
            .exclude(pk=self.pk)
            .filter(cosecha__isnull=True)
            .exclude(estado=self.Estado.ANULADA)
            .exists()
        )

        if siembra_activa:
            raise ValidationError("El lote ya posee una siembra activa.")

    def save(self, *args, **kwargs):

        self.full_clean()

        super().save(*args, **kwargs)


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

    def clean(self):
        if self._state.adding and self.siembra_id:
            estado_siembra = Siembra.objects.filter(pk=self.siembra_id).values_list(
                "estado",
                flat=True,
            ).first()
            if estado_siembra != Siembra.Estado.CONFIRMADA:
                raise ValidationError(
                    {
                        "siembra": (
                            "Solo se puede cosechar una siembra confirmada."
                        )
                    }
                )

        if (
            self.cantidad_cosechada is not None
            and self.cantidad_cosechada <= 0
        ):
            raise ValidationError("La cantidad cosechada debe ser mayor a 0.")

        if self.siembra_id and self.unidad_medida_id:
            cultivo_id = (
                Siembra.objects.filter(pk=self.siembra_id)
                .values_list("cultivo_id", flat=True)
                .first()
            )
            if cultivo_id and not _unidad_permitida(
                cultivo_id,
                self.unidad_medida_id,
                UnidadPermitida.Etapa.COSECHA,
            ):
                raise ValidationError(
                    {
                        "unidad_medida": (
                            "La unidad seleccionada no está permitida para "
                            "cosechar este cultivo."
                        )
                    }
                )

    def save(self, *args, **kwargs):

        self.full_clean()

        super().save(*args, **kwargs)
