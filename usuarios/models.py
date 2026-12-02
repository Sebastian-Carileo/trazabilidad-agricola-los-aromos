from django.db import models
from django.contrib.auth.models import AbstractUser


class Usuario(AbstractUser):

    rut = models.CharField("RUT", max_length=12, unique=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.rut}"
