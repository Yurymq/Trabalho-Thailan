from django.db import models
from django.conf import settings
from django.utils import timezone

class Veiculo(models.Model):
    placa = models.CharField(max_length=10, unique=True)
    foto = models.ImageField(upload_to='veiculos/', blank=True, null=True)
    colaborador = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return self.placa

class Registro(models.Model):
    veiculo = models.ForeignKey(Veiculo, on_delete=models.CASCADE, related_name='registros')
    operador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )
    entrada = models.DateTimeField(default=timezone.now)
    saida = models.DateTimeField(null=True, blank=True)
    permanencia = models.DurationField(null=True, blank=True)