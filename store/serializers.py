from rest_framework import serializers
from .models import (
    Products,
    Categories,
    Brands,
    ProductImages,
    ProductVariants,
)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Categories
        fields = "__all__"


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brands
        fields = "__all__"


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImages
        fields = (
            "image_id",
            "image_url",
            "alt_text",
            "is_primary",
            "display_order",
        )


class ProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariants
        fields = (
            "variant_id",
            "variant_sku",
            "size",
            "color",
            "color_hex",
            "stock_quantity",
            "additional_price",
            "is_active",
        )


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(
        source="category.category_name",
        read_only=True
    )

    brand_name = serializers.CharField(
        source="brand.brand_name",
        read_only=True
    )

    images = ProductImageSerializer(
        source="productimages_set",
        many=True,
        read_only=True
    )

    variants = ProductVariantSerializer(
        source="productvariants_set",
        many=True,
        read_only=True
    )

    class Meta:
        model = Products
        fields = "__all__"