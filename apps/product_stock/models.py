import os

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.db import models
from decimal import Decimal


def get_product_storage():
    return FileSystemStorage(location=os.path.join(settings.BASE_DIR, 'product_images'))


class Category(models.Model):
    name = models.CharField(max_length=100)
    parent = models.ForeignKey(
        'self', null=True, blank=True,
        on_delete=models.PROTECT, related_name='children'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f"{self.parent.name} › {self.name}" if self.parent_id else self.name

    def family_ids(self):
        """This category + its sub-categories. Use in reports/filters."""
        return [self.pk, *self.children.exclude(pk=self.pk).values_list('pk', flat=True)]

    def clean(self):
        self.name = (self.name or '').strip()
        if self.parent_id:
            if self.pk and self.parent_id == self.pk:
                raise ValidationError({'parent': 'A category cannot be its own parent.'})
            if self.parent.parent_id:
                raise ValidationError({'parent': 'Parent must be a main category (only two levels allowed).'})
            if self.parent.name.lower() == self.name.lower():
                raise ValidationError({'name': 'Sub-category name cannot be the same as its parent.'})
            if self.pk and self.children.exclude(pk=self.pk).exists():
                raise ValidationError({'parent': 'This category has sub-categories, so it must stay a main category.'})
        dup = Category.objects.filter(name__iexact=self.name, parent_id=self.parent_id).exclude(pk=self.pk)
        if dup.exists():
            raise ValidationError({'name': 'This name already exists under the same parent.'})


class Product(models.Model):
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=50, unique=True)
    barcode = models.CharField(max_length=50, unique=True, null=True, blank=True)
    hsn_code = models.CharField(max_length=20, blank=True)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    unit = models.CharField(max_length=20, default='pcs')
    mrp = models.DecimalField(max_digits=10, decimal_places=2)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2)
    reorder_level = models.PositiveIntegerField(default=0)
    stock = models.IntegerField(default=0)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='products'
    )
    is_active = models.BooleanField(default=True)
    image = models.FileField(upload_to='products/', storage=get_product_storage, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.sku})"


class ProductPriceHistory(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='price_history'
    )
    old_selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    new_selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    old_purchase_price = models.DecimalField(max_digits=10, decimal_places=2)
    new_purchase_price = models.DecimalField(max_digits=10, decimal_places=2)
    changed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.name} price change"


class StockMovement(models.Model):
    MOVEMENT_TYPES = [
        ('IN', 'Stock In'),
        ('OUT', 'Stock Out'),
        ('ADJUST', 'Adjustment'),
    ]

    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name='movements'
    )
    movement_type = models.CharField(max_length=10, choices=MOVEMENT_TYPES)
    quantity = models.IntegerField()
    reason = models.CharField(max_length=200, blank=True)
    reference = models.CharField(max_length=100, blank=True)
    balance_after = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.name} {self.movement_type} {self.quantity}"


class Purchase(models.Model):
    purchase_no = models.CharField(max_length=20, unique=True, editable=False)
    supplier_name = models.CharField(max_length=150)
    invoice_no = models.CharField(max_length=60, blank=True)
    date = models.DateField()
    notes = models.CharField(max_length=300, blank=True)
    subtotal = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    gst_amount = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=16, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.purchase_no} - {self.supplier_name}"


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='purchase_items')
    quantity = models.PositiveIntegerField()
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    @property
    def subtotal(self):
        return self.quantity * self.unit_cost

    @property
    def gst_amount(self):
        return (self.subtotal * self.gst_rate / Decimal('100')).quantize(Decimal('0.01'))

    @property
    def total(self):
        return self.subtotal + self.gst_amount

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"