from django.shortcuts import render

# Create your views here.
from rest_framework import viewsets, filters
from rest_framework.permissions import AllowAny
from .models import Products, Categories, Brands
from .serializers import (
    ProductSerializer,
    CategorySerializer,
    BrandSerializer,
)


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]

    queryset = Products.objects.filter(
        is_active=1
    ).select_related(
        "category", "brand"
    ).prefetch_related(
        "productimages_set",
        "productvariants_set"
    ).order_by("product_id")

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "product_name",
        "description",
        "sku",
        "brand__brand_name",
        "category__category_name",
    ]

    ordering_fields = [
        "price",
        "rating",
        "created_at",
        "product_name",
    ]

    def get_queryset(self):
        queryset = super().get_queryset()

        category = self.request.query_params.get("category")
        brand = self.request.query_params.get("brand")

        if category:
            queryset = queryset.filter(
                category__slug=category
            )

        if brand:
            queryset = queryset.filter(
                brand__brand_name__iexact=brand
            )

        return queryset


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Categories.objects.filter(
        is_active=1
    ).order_by("display_order")

    serializer_class = CategorySerializer
    permission_classes = [AllowAny]


class BrandViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Brands.objects.filter(
        is_active=1
    ).order_by("brand_name")

    serializer_class = BrandSerializer
    permission_classes = [AllowAny]