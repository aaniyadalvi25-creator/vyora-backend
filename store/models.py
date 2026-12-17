# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models


class Brands(models.Model):
    brand_id = models.AutoField(primary_key=True)
    brand_name = models.CharField(unique=True, max_length=100)
    description = models.TextField(blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    website = models.CharField(max_length=255, blank=True, null=True)
    logo_url = models.CharField(max_length=500, blank=True, null=True)
    is_active = models.IntegerField(blank=True, null=True, db_default=1)
    created_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'brands'


class CartItems(models.Model):
    cart_item_id = models.AutoField(primary_key=True)
    cart = models.ForeignKey('Carts', models.DO_NOTHING)
    product = models.ForeignKey('Products', models.DO_NOTHING)
    variant = models.ForeignKey('ProductVariants', models.DO_NOTHING, related_name='cartitems_variant_set')
    quantity = models.PositiveIntegerField(db_default=1)
    added_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())
    updated_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'cart_items'
        unique_together = (('cart', 'variant'),)


class Carts(models.Model):
    cart_id = models.AutoField(primary_key=True)
    customer = models.OneToOneField('Customers', models.DO_NOTHING, blank=True, null=True)
    guest_token = models.CharField(unique=True, max_length=128, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())
    updated_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'carts'


class Categories(models.Model):
    category_id = models.AutoField(primary_key=True)
    category_name = models.CharField(unique=True, max_length=100)
    slug = models.CharField(unique=True, max_length=100)
    description = models.TextField(blank=True, null=True)
    image_url = models.CharField(max_length=500, blank=True, null=True)
    display_order = models.IntegerField(blank=True, null=True, db_default=0)
    is_active = models.IntegerField(blank=True, null=True, db_default=1)

    class Meta:
        managed = False
        db_table = 'categories'


class Collections(models.Model):
    collection_id = models.AutoField(primary_key=True)
    collection_name = models.CharField(max_length=150)
    slug = models.CharField(unique=True, max_length=150)
    description = models.TextField(blank=True, null=True)
    banner_image = models.CharField(max_length=500, blank=True, null=True)
    is_active = models.IntegerField(blank=True, null=True, db_default=1)
    created_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'collections'


class Coupons(models.Model):
    coupon_id = models.AutoField(primary_key=True)
    coupon_code = models.CharField(unique=True, max_length=50)
    description = models.CharField(max_length=255, blank=True, null=True)
    discount_type = models.CharField(max_length=10)
    discount_value = models.DecimalField(max_digits=12, decimal_places=2)
    minimum_order_amount = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True, db_default='0.00')
    maximum_discount = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    usage_limit = models.PositiveIntegerField(blank=True, null=True)
    used_count = models.PositiveIntegerField(blank=True, null=True, db_default=0)
    valid_from = models.DateTimeField(blank=True, null=True)
    valid_until = models.DateTimeField(blank=True, null=True)
    is_active = models.IntegerField(blank=True, null=True, db_default=1)

    class Meta:
        managed = False
        db_table = 'coupons'


class CustomerAddresses(models.Model):
    address_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey('Customers', models.DO_NOTHING)
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True, null=True)
    landmark = models.CharField(max_length=150, blank=True, null=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=15)
    country = models.CharField(max_length=100, blank=True, null=True, db_default='India')
    address_type = models.CharField(max_length=30, blank=True, null=True, db_default='Home')
    is_default = models.IntegerField(blank=True, null=True, db_default=0)
    created_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'customer_addresses'


class Customers(models.Model):
    customer_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    email = models.CharField(unique=True, max_length=150)
    password_hash = models.CharField(max_length=255)
    phone = models.CharField(max_length=20, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=30, blank=True, null=True)
    status = models.CharField(max_length=8, blank=True, null=True, db_default='Active')
    created_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())
    updated_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'customers'


class NewsletterSubscribers(models.Model):
    subscriber_id = models.AutoField(primary_key=True)
    email = models.CharField(unique=True, max_length=150)
    is_active = models.IntegerField(blank=True, null=True, db_default=1)
    subscribed_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'newsletter_subscribers'


class Notifications(models.Model):
    notification_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customers, models.DO_NOTHING)
    title = models.CharField(max_length=150)
    message = models.TextField()
    notification_type = models.CharField(max_length=50, blank=True, null=True)
    is_read = models.IntegerField(blank=True, null=True, db_default=0)
    created_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'notifications'


class OrderItems(models.Model):
    order_item_id = models.AutoField(primary_key=True)
    order = models.ForeignKey('Orders', models.DO_NOTHING)
    product = models.ForeignKey('Products', models.DO_NOTHING)
    variant = models.ForeignKey('ProductVariants', models.DO_NOTHING, related_name='orderitems_variant_set')
    product_name = models.CharField(max_length=255)
    sku = models.CharField(max_length=80)
    size = models.CharField(max_length=50, blank=True, null=True)
    color = models.CharField(max_length=100, blank=True, null=True)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    total_price = models.GeneratedField(expression=models.F('quantity') * models.F('unit_price'), output_field=models.DecimalField(max_digits=12, decimal_places=2), db_persist=True)

    class Meta:
        managed = False
        db_table = 'order_items'


class Orders(models.Model):
    order_id = models.AutoField(primary_key=True)
    order_number = models.CharField(unique=True, max_length=50)
    customer = models.ForeignKey(Customers, models.DO_NOTHING)
    address = models.ForeignKey(CustomerAddresses, models.DO_NOTHING, blank=True, null=True)
    coupon = models.ForeignKey(Coupons, models.DO_NOTHING, blank=True, null=True)
    shipping_name = models.CharField(max_length=150)
    shipping_phone = models.CharField(max_length=20)
    shipping_address = models.TextField()
    shipping_city = models.CharField(max_length=100)
    shipping_state = models.CharField(max_length=100)
    shipping_postal_code = models.CharField(max_length=15)
    shipping_country = models.CharField(max_length=100, blank=True, null=True, db_default='India')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True, db_default='0.00')
    shipping_charge = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True, db_default='0.00')
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True, db_default='0.00')
    total_amount = models.GeneratedField(expression=models.F('subtotal') - models.F('discount_amount') + models.F('shipping_charge') + models.F('tax_amount'), output_field=models.DecimalField(max_digits=12, decimal_places=2), db_persist=True)
    currency = models.CharField(max_length=3, blank=True, null=True, db_default='INR')
    order_status = models.CharField(max_length=16, blank=True, null=True, db_default='Pending')
    payment_status = models.CharField(max_length=18, blank=True, null=True, db_default='Pending')
    order_date = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())
    updated_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'orders'


class Payments(models.Model):
    payment_id = models.AutoField(primary_key=True)
    order = models.ForeignKey(Orders, models.DO_NOTHING)
    transaction_id = models.CharField(unique=True, max_length=100, blank=True, null=True)
    payment_method = models.CharField(max_length=16)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, blank=True, null=True, db_default='INR')
    payment_status = models.CharField(max_length=18, blank=True, null=True, db_default='Pending')
    is_simulated = models.IntegerField(blank=True, null=True, db_default=1)
    payment_date = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'payments'


class ProductCollections(models.Model):
    pk = models.CompositePrimaryKey('product_id', 'collection_id')
    product = models.ForeignKey('Products', models.DO_NOTHING)
    collection = models.ForeignKey(Collections, models.DO_NOTHING)

    class Meta:
        managed = False
        db_table = 'product_collections'


class ProductImages(models.Model):
    image_id = models.AutoField(primary_key=True)
    product = models.ForeignKey('Products', models.DO_NOTHING)
    image_url = models.TextField()
    alt_text = models.CharField(max_length=255, blank=True, null=True)
    is_primary = models.IntegerField(blank=True, null=True, db_default=0)
    display_order = models.IntegerField(blank=True, null=True, db_default=0)

    class Meta:
        managed = False
        db_table = 'product_images'


class ProductVariants(models.Model):
    variant_id = models.AutoField(primary_key=True)
    product = models.ForeignKey('Products', models.DO_NOTHING)
    variant_sku = models.CharField(unique=True, max_length=80)
    size = models.CharField(max_length=50, db_default='One Size')
    color = models.CharField(max_length=100)
    color_hex = models.CharField(max_length=10, blank=True, null=True)
    stock_quantity = models.PositiveIntegerField(blank=True, null=True, db_default=0)
    additional_price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True, db_default='0.00')
    is_active = models.IntegerField(blank=True, null=True, db_default=1)

    class Meta:
        managed = False
        db_table = 'product_variants'
        unique_together = (('product', 'size', 'color'), ('variant_id', 'product'),)


class Products(models.Model):
    product_id = models.AutoField(primary_key=True)
    sku = models.CharField(unique=True, max_length=30)
    product_name = models.CharField(max_length=255)
    slug = models.CharField(unique=True, max_length=255)
    category = models.ForeignKey('Categories', models.DO_NOTHING)
    subcategory = models.ForeignKey('Subcategories', models.DO_NOTHING, related_name='products_subcategory_set', blank=True, null=True)
    brand = models.ForeignKey(Brands, models.DO_NOTHING, blank=True, null=True)
    seller = models.ForeignKey('Sellers', models.DO_NOTHING, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    material = models.CharField(max_length=500, blank=True, null=True)
    care_instructions = models.TextField(blank=True, null=True)
    unit_label = models.CharField(max_length=150, blank=True, null=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    original_price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, blank=True, null=True, db_default='INR')
    rating = models.DecimalField(max_digits=3, decimal_places=2, blank=True, null=True, db_default='0.00')
    review_count = models.PositiveIntegerField(blank=True, null=True, db_default=0)
    is_featured = models.IntegerField(blank=True, null=True, db_default=0)
    is_bestseller = models.IntegerField(blank=True, null=True, db_default=0)
    is_new = models.IntegerField(blank=True, null=True, db_default=0)
    is_trending = models.IntegerField(blank=True, null=True, db_default=0)
    is_low_stock = models.IntegerField(blank=True, null=True, db_default=0)
    is_active = models.IntegerField(blank=True, null=True, db_default=1)
    created_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())
    updated_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'products'


class Returns(models.Model):
    return_id = models.AutoField(primary_key=True)
    order_item = models.ForeignKey(OrderItems, models.DO_NOTHING)
    return_quantity = models.PositiveIntegerField(db_default=1)
    return_reason = models.TextField()
    return_status = models.CharField(max_length=9, blank=True, null=True, db_default='Requested')
    refund_amount = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True, db_default='0.00')
    requested_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())
    resolved_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'returns'


class Reviews(models.Model):
    review_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customers, models.DO_NOTHING)
    product = models.ForeignKey(Products, models.DO_NOTHING)
    rating = models.IntegerField()
    review_title = models.CharField(max_length=150, blank=True, null=True)
    review_text = models.TextField(blank=True, null=True)
    is_verified_purchase = models.IntegerField(blank=True, null=True, db_default=0)
    is_approved = models.IntegerField(blank=True, null=True, db_default=0)
    created_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'reviews'
        unique_together = (('customer', 'product'),)


class Sellers(models.Model):
    seller_id = models.AutoField(primary_key=True)
    seller_name = models.CharField(max_length=150)
    business_name = models.CharField(max_length=150, blank=True, null=True)
    email = models.CharField(unique=True, max_length=150, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    gst_number = models.CharField(max_length=30, blank=True, null=True)
    is_active = models.IntegerField(blank=True, null=True, db_default=1)
    created_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'sellers'


class ShipmentUpdates(models.Model):
    update_id = models.AutoField(primary_key=True)
    shipment = models.ForeignKey('Shipments', models.DO_NOTHING)
    tracking_status = models.CharField(max_length=100)
    location = models.CharField(max_length=150, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'shipment_updates'


class Shipments(models.Model):
    shipment_id = models.AutoField(primary_key=True)
    order = models.ForeignKey(Orders, models.DO_NOTHING)
    courier_name = models.CharField(max_length=100, blank=True, null=True)
    tracking_number = models.CharField(unique=True, max_length=100, blank=True, null=True)
    shipment_status = models.CharField(max_length=16, blank=True, null=True, db_default='Pending')
    shipped_at = models.DateTimeField(blank=True, null=True)
    estimated_delivery = models.DateField(blank=True, null=True)
    delivered_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'shipments'


class Subcategories(models.Model):
    subcategory_id = models.AutoField(primary_key=True)
    category = models.ForeignKey(Categories, models.DO_NOTHING)
    subcategory_name = models.CharField(max_length=100)
    slug = models.CharField(max_length=100)
    is_active = models.IntegerField(blank=True, null=True, db_default=1)

    class Meta:
        managed = False
        db_table = 'subcategories'
        unique_together = (('category', 'subcategory_name'), ('category', 'slug'), ('subcategory_id', 'category'),)


class WishlistItems(models.Model):
    wishlist_item_id = models.AutoField(primary_key=True)
    wishlist = models.ForeignKey('Wishlists', models.DO_NOTHING)
    product = models.ForeignKey(Products, models.DO_NOTHING)
    added_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'wishlist_items'
        unique_together = (('wishlist', 'product'),)


class Wishlists(models.Model):
    wishlist_id = models.AutoField(primary_key=True)
    customer = models.OneToOneField(Customers, models.DO_NOTHING, blank=True, null=True)
    guest_token = models.CharField(unique=True, max_length=128, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True, db_default=models.functions.Now())

    class Meta:
        managed = False
        db_table = 'wishlists'


class GoogleIdentities(models.Model):
    google_identity_id = models.AutoField(primary_key=True)
    customer = models.OneToOneField(
        Customers,
        models.DO_NOTHING,
        db_column='customer_id'
    )
    google_sub = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(
        blank=True,
        null=True,
        db_default=models.functions.Now()
    )

    class Meta:
        managed = False
        db_table = 'google_identities'


class GoogleLoginChallenges(models.Model):
    nonce = models.CharField(max_length=64, primary_key=True)
    created_at = models.DateTimeField(
        db_default=models.functions.Now()
    )
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'google_login_challenges'
