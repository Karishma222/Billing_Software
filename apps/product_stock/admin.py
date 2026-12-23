from django.contrib import admin

from .models import (Category, Product, ProductPriceHistory, Purchase,
                     PurchaseItem, StockMovement)


class ReadOnlyAdmin(admin.ModelAdmin):
    """View only: stock data must change through Stock In / Out / Purchase pages."""
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'is_active', 'created_at')
    list_filter = ('is_active', 'parent')
    search_fields = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'category', 'selling_price', 'stock', 'is_active')
    list_filter = ('is_active', 'category')
    search_fields = ('name', 'sku', 'barcode')
    readonly_fields = ('stock',)


@admin.register(ProductPriceHistory)
class PriceHistoryAdmin(ReadOnlyAdmin):
    list_display = ('product', 'old_selling_price', 'new_selling_price', 'changed_at')


@admin.register(StockMovement)
class StockMovementAdmin(ReadOnlyAdmin):
    list_display = ('created_at', 'product', 'movement_type', 'quantity', 'balance_after', 'reason', 'reference')
    list_filter = ('movement_type',)
    search_fields = ('product__name', 'product__sku', 'reference')


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Purchase)
class PurchaseAdmin(ReadOnlyAdmin):
    list_display = ('purchase_no', 'supplier_name', 'invoice_no', 'date', 'total')
    search_fields = ('purchase_no', 'supplier_name', 'invoice_no')
    readonly_fields = ('purchase_no',)
    inlines = [PurchaseItemInline]