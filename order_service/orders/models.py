from django.db import models


class Order(models.Model):
    product_id = models.IntegerField()
    quantity = models.PositiveIntegerField()

    def __str__(self):
        return f'{self.product_id}-{self.quantity}'
