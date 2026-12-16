from django.contrib import admin
from . import models


admin.site.site_header = "VYORA Administration"
admin.site.site_title = "VYORA Admin"
admin.site.index_title = "Store Management Dashboard"


class SafeReadOnlyAdmin(admin.ModelAdmin):

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.Products)
class ProductsAdmin(SafeReadOnlyAdmin):
    list_display = (
        "product_id",
        "product_name",
        "sku",
        "category",
        "price",
        "is_active",
    )

    search_fields = (
        "product_name",
        "sku",
    )

    list_filter = (
        "category",
        "brand",
        "is_active",
    )


@admin.register(models.Categories)
class CategoriesAdmin(SafeReadOnlyAdmin):
    list_display = (
        "category_id",
        "category_name",
        "slug",
        "is_active",
    )


@admin.register(models.Customers)
class CustomersAdmin(SafeReadOnlyAdmin):
    exclude = ("password_hash",)

    list_display = (
        "customer_id",
        "first_name",
        "last_name",
        "email",
        "status",
    )

    search_fields = (
        "first_name",
        "last_name",
        "email",
    )


@admin.register(models.Orders)
class OrdersAdmin(SafeReadOnlyAdmin):
    list_display = (
        "order_number",
        "customer",
        "total_amount",
        "order_status",
        "payment_status",
        "order_date",
    )

    list_filter = (
        "order_status",
        "payment_status",
    )


admin.site.register([
    models.Brands,
    models.Subcategories,
    models.Sellers,
    models.ProductImages,
    models.ProductVariants,
    models.Collections,
    models.CustomerAddresses,
    models.Carts,
    models.CartItems,
    models.Wishlists,
    models.WishlistItems,
    models.Coupons,
    models.OrderItems,
    models.Payments,
    models.Shipments,
    models.ShipmentUpdates,
    models.Returns,
    models.Notifications,
    models.Reviews,
    models.NewsletterSubscribers,
], SafeReadOnlyAdmin)