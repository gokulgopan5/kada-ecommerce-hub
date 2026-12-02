
from django.contrib import admin

from .models import (
    Category,
    Product,
    ProductVariant,
    ProductImage,
    ProductSize,
    Cart,
    CartItem,
    Order,
    OrderItem,
)


# CATEGORY ADMIN
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'created_at')
    search_fields = ('name',)
    list_filter = ('is_active',)


# PRODUCT ADMIN
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'category',
        'price',
        'stock_quantity',
        'is_active',
    )
    search_fields = ('name',)
    list_filter = ('category', 'is_active')


# PRODUCT VARIANT ADMIN
class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class ProductSizeInline(admin.TabularInline):
    model = ProductSize
    extra = 3


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = (
        'product',
        'color_name',
        'color_code',
        'stock_quantity',
        'is_active',
    )
    list_filter = ('color_name', 'is_active')
    search_fields = ('product__name', 'color_name')
    inlines = [ProductImageInline, ProductSizeInline]


# CART ADMIN
class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ('price_at_add', 'added_at')


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('id', 'session_key', 'created_at', 'updated_at')
    search_fields = ('session_key',)
    inlines = [CartItemInline]


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = (
        'cart',
        'variant',
        'size',
        'quantity',
        'price_at_add',
        'added_at',
    )
    list_filter = ('size',)
    search_fields = ('variant__product__name', 'variant__color_name')


# ORDER ITEM INLINE
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False

    readonly_fields = (
        'product',
        'product_name',
        'color_name',
        'size',
        'quantity',
        'unit_price',
        'subtotal',
    )


# ORDER ADMIN
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        'order_number',
        'customer_name',
        'email',
        'total_amount',
        'payment_method',
        'payment_status',
        'order_status',
        'created_at',
    )

    list_filter = (
        'order_status',
        'payment_method',
        'payment_status',
        'created_at',
    )

    search_fields = (
        'order_number',
        'customer_name',
        'email',
        'phone',
    )

    readonly_fields = (
        'order_number',
        'created_at',
        'updated_at',
    )

    inlines = [OrderItemInline]

    fieldsets = (
        ('Order Information', {
            'fields': (
                'order_number',
                'user',
                'order_status',
                'created_at',
                'updated_at',
            )
        }),
        ('Customer Details', {
            'fields': (
                'customer_name',
                'email',
                'phone',
            )
        }),
        ('Delivery Address', {
            'fields': (
                'address_line_1',
                'address_line_2',
                'city',
                'state',
                'postal_code',
                'landmark',
            )
        }),
        ('Payment Information', {
            'fields': (
                'payment_method',
                'payment_status',
                'subtotal',
                'shipping_charge',
                'total_amount',
            )
        }),
    )
