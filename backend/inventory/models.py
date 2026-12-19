from django.core.validators import MinValueValidator
from django.db import models
from django.conf import settings

from accounts.models import Company


class Warehouse(models.Model):
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="warehouses"
    )
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "name"], name="unique_warehouse_name_per_company"
            )
        ]

    def __str__(self):
        return self.name


class Product(models.Model):
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="products"
    )
    sku = models.CharField(max_length=50)
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=100, blank=True)
    unit_of_measure = models.CharField(max_length=20, default="pcs")
    cost_price = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    selling_price = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    reorder_level = models.PositiveIntegerField(default=0)
    
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "sku"], name="unique_sku_per_company"
            )
        ]

    def __str__(self):
        return f"{self.sku} - {self.name}"


class StockLevel(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="stock_levels"
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.CASCADE, related_name="stock_levels"
    )
    quantity = models.IntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["product", "warehouse"], name="unique_level_per_product_warehouse"
            )
        ]


class StockMovement(models.Model):
    class Type(models.TextChoices):
        PURCHASE_IN = "PURCHASE_IN", "Purchase in"
        SALE_OUT = "SALE_OUT", "Sale out"
        TRANSFER = "TRANSFER", "Transfer"

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="movements"
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    movement_type = models.CharField(max_length=20, choices=Type.choices)
    from_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movements_out",
    )
    to_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movements_in",
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_cost = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    reference_number = models.CharField(max_length=50, blank=True)
    note = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]