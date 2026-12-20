from django.db import models
from django.conf import settings


class Product(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=100)
    image_url = models.URLField(blank=True)
    stock = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name


class Order(models.Model):
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT
    )
    quantity = models.PositiveIntegerField(default=1)
    total_price = models.DecimalField(
        max_digits=12, decimal_places=2
    )
    ordered_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=30,
        choices=[
            ('Placed', 'Placed'),
            ('Packed', 'Packed'),
            ('Shipped', 'Shipped'),
            ('Out for Delivery', 'Out for Delivery'),
            ('Delivered', 'Delivered'),
        ],
        default='Placed'
    )
   
    order_token = models.UUIDField(
        unique=True,
        null=True,
        blank=True,
        editable=False
    )

    def __str__(self):
        return f"Order #{self.id}"