from django.contrib import admin
from .models import Product, Order


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock')
    search_fields = ('name', 'category')
    list_filter = ('category',)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'customer', 'product',
        'quantity', 'total_price', 'status'
    )
    list_filter = ('status', 'ordered_at')
    search_fields = ('customer__username', 'product__name')
    readonly_fields = ('ordered_at',)