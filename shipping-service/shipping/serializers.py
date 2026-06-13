from rest_framework import serializers
from .models import Shipment


class ShipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipment
        fields = [
            'id', 'order_id', 'vendor_id', 'address', 'tracking_number',
            'status', 'shipping_fee', 'estimated_delivery',
            'shipped_at', 'delivered_at',
            'created_at', 'updated_at',
        ]


class ShipmentCreateSerializer(serializers.Serializer):
    order_id = serializers.CharField()
    address = serializers.CharField()
    vendor_id = serializers.IntegerField(required=False, allow_null=True)


class ShipmentStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=['Processing', 'Picked_up', 'In_transit', 'Delivered', 'Cancelled']
    )


class ShippingFeeCalculateSerializer(serializers.Serializer):
    """Tính phí vận chuyển giả lập."""
    origin_address = serializers.CharField(required=False, default='Hà Nội')
    destination_address = serializers.CharField(required=False, default='TP.HCM')
    weight_kg = serializers.FloatField(required=False, default=1.0)
    quantity = serializers.IntegerField(required=False, default=1)


class WebhookSimulateSerializer(serializers.Serializer):
    """Webhook giả lập — tự động xác nhận ship."""
    order_id = serializers.IntegerField()
