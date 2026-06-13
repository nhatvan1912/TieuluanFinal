from rest_framework import serializers
from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    subtotal = serializers.FloatField(read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'product_id', 'product_name', 'product_image', 'quantity', 'price', 'subtotal']


class SubOrderSerializer(serializers.ModelSerializer):
    """Lightweight serializer for sub-orders listed inside a parent order."""
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'vendor_id', 'total_price', 'final_price',
            'status', 'created_at', 'items',
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    sub_orders = SubOrderSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'user_id', 'total_price', 'discount_amount', 'final_price',
            'status', 'shipping_address', 'payment_method', 'note',
            'parent_order_id', 'vendor_id', 'is_parent',
            'created_at', 'updated_at', 'items', 'sub_orders',
        ]


class OrderItemCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)
    price = serializers.FloatField()
    product_name = serializers.CharField(required=False, default='')
    product_image = serializers.CharField(required=False, default='')
    vendor_id = serializers.IntegerField(required=False, allow_null=True)


class OrderCreateSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    items = OrderItemCreateSerializer(many=True)
    shipping_address = serializers.CharField(required=False, default='')
    payment_method = serializers.ChoiceField(
        choices=['COD', 'BANK_TRANSFER', 'MOMO'],
        default='COD'
    )
    note = serializers.CharField(required=False, default='', allow_blank=True)
