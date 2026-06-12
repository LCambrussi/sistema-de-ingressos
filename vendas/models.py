from django.db import models

class Setor(models.Model):
    nome = models.CharField(max_length=100, unique=True)
    capacidade_total = models.IntegerField()
    ingressos_disponiveis = models.IntegerField()
    preco = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.nome} - Restam: {self.ingressos_disponiveis}"