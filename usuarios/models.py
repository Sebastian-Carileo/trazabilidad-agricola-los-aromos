from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.utils.functional import cached_property
from .validators import (
    normalizar_nombre,
    normalizar_rut,
    validar_nombre,
    validar_rut,
)


RUT_DUPLICATE_MESSAGE = "El RUT utilizado ya tiene una cuenta asociada."


class Usuario(AbstractUser):

    rut = models.CharField("RUT", max_length=12, unique=True)
    REQUIRED_FIELDS = ["email", "rut"]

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

    def clean(self):
        super().clean()
        errors = {}

        if self.rut:
            try:
                self.rut = normalizar_rut(self.rut)
                validar_rut(self.rut)
                usuarios_con_rut = type(self)._default_manager.filter(rut=self.rut)
                if self.pk:
                    usuarios_con_rut = usuarios_con_rut.exclude(pk=self.pk)
                if usuarios_con_rut.exists():
                    errors["rut"] = ValidationError(
                        RUT_DUPLICATE_MESSAGE,
                        code="duplicate_rut",
                    )
            except ValidationError as error:
                errors["rut"] = error

        for field in ("first_name", "last_name"):
            nombre = normalizar_nombre(getattr(self, field))
            setattr(self, field, nombre)
            try:
                validar_nombre(nombre)
            except ValidationError as error:
                errors[field] = error

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        rut_normalizado = normalizar_rut(self.rut)
        validar_rut(rut_normalizado)
        usuarios_con_rut = type(self)._default_manager.db_manager(
            kwargs.get("using") or self._state.db
        ).filter(rut=rut_normalizado)
        if not self._state.adding:
            usuarios_con_rut = usuarios_con_rut.exclude(pk=self.pk)
        if usuarios_con_rut.exists():
            raise ValidationError({"rut": RUT_DUPLICATE_MESSAGE})

        if rut_normalizado != self.rut:
            self.rut = rut_normalizado
            update_fields = kwargs.get("update_fields")
            if update_fields is not None and "rut" not in update_fields:
                kwargs["update_fields"] = (*update_fields, "rut")

        super().save(*args, **kwargs)

    @cached_property
    def _nombres_grupos(self):
        # Una consulta por instancia; en una petición el usuario no cambia de grupos.
        return frozenset(self.groups.values_list("name", flat=True))

    @property
    def es_administrador(self):
        return "Administrador" in self._nombres_grupos

    @property
    def es_supervisor(self):
        return "Supervisor" in self._nombres_grupos

    @property
    def es_operario(self):
        return "Operario" in self._nombres_grupos

    @property
    def es_calidad(self):
        return "Calidad" in self._nombres_grupos
