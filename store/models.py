from decimal import Decimal

from django.contrib.auth.models import User
from django.db import models


class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self) -> str:
        return str(self.name)


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.PROTECT)
    full_name = models.CharField(max_length=200)

    def __str__(self) -> str:
        return str(self.full_name)


class Unit(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self) -> str:
        return str(self.name)


class Supplier(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self) -> str:
        return str(self.name)


class Manufacturer(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self) -> str:
        return str(self.name)


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self) -> str:
        return str(self.name)


class Product(models.Model):
    @property
    def discounted_price(self) -> Decimal:
        return (self.price * (Decimal("100") - Decimal(self.discount))) / Decimal("100")

    sku = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=200)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT)
    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.PROTECT)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    discount = models.PositiveSmallIntegerField(default=0)  # type: ignore[arg-type]
    stock = models.PositiveIntegerField(default=0)  # type: ignore[arg-type]
    description = models.TextField(blank=True)
    image = models.CharField(max_length=255, blank=True)

    def __str__(self) -> str:
        return f"{self.sku} - {self.name}"


class PickupPoint(models.Model):
    address = models.CharField(max_length=255)

    def __str__(self) -> str:
        return str(self.address)


class OrderStatus(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self) -> str:
        return str(self.name)


class Order(models.Model):
    number = models.PositiveIntegerField(unique=True)
    order_date = models.DateField()
    delivery_date = models.DateField()
    pickup_point = models.ForeignKey(PickupPoint, on_delete=models.PROTECT)
    customer = models.ForeignKey(User, on_delete=models.PROTECT)
    code = models.CharField(max_length=20)
    status = models.ForeignKey(OrderStatus, on_delete=models.PROTECT)

    def __str__(self) -> str:
        return f"Order {self.number}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["order", "product"], name="uniq_order_product"
            )
        ]
