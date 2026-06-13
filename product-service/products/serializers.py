from rest_framework import serializers
from .models import Product, Category, Book, Electronics, Fashion


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name']


class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ['author', 'publisher', 'isbn']


class ElectronicsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Electronics
        fields = ['brand', 'warranty']


class FashionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fashion
        fields = ['size', 'color']


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    book = BookSerializer(read_only=True)
    electronics = ElectronicsSerializer(read_only=True)
    fashion = FashionSerializer(read_only=True)

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'description', 'price', 'stock',
            'category_id', 'category_name', 'vendor_id', 'image',
            'is_active', 'created_at', 'updated_at',
            'book', 'electronics', 'fashion',
        ]


class ProductCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default='')
    price = serializers.FloatField()
    stock = serializers.IntegerField()
    category_id = serializers.IntegerField()
    vendor_id = serializers.IntegerField(required=False, allow_null=True)
    image = serializers.CharField(required=False, allow_blank=True)

    # Book fields
    author = serializers.CharField(required=False, allow_blank=True)
    publisher = serializers.CharField(required=False, allow_blank=True)
    isbn = serializers.CharField(required=False, allow_blank=True)

    # Electronics fields
    brand = serializers.CharField(required=False, allow_blank=True)
    warranty = serializers.IntegerField(required=False)

    # Fashion fields
    size = serializers.CharField(required=False, allow_blank=True)
    color = serializers.CharField(required=False, allow_blank=True)


class StockActionSerializer(serializers.Serializer):
    """For stock deduct/restore endpoints."""
    quantity = serializers.IntegerField(min_value=1)
