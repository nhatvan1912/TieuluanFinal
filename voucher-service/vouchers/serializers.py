from rest_framework import serializers
from .models import Voucher, VoucherUsage


class VoucherSerializer(serializers.ModelSerializer):
    is_valid = serializers.BooleanField(read_only=True)

    class Meta:
        model = Voucher
        fields = [
            'id', 'code', 'description', 'discount_type', 'discount_value',
            'min_order_amount', 'max_discount', 'usage_limit', 'used_count',
            'max_per_user', 'valid_from', 'valid_to',
            'is_active', 'is_valid', 'vendor_id', 'created_at', 'updated_at',
        ]


class VoucherCreateSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=50)
    description = serializers.CharField(required=False, default='', allow_blank=True)
    discount_type = serializers.ChoiceField(choices=['percentage', 'fixed'])
    discount_value = serializers.FloatField(min_value=0)
    min_order_amount = serializers.FloatField(required=False, default=0)
    max_discount = serializers.FloatField(required=False, allow_null=True)
    usage_limit = serializers.IntegerField(required=False, default=100)
    max_per_user = serializers.IntegerField(required=False, default=1)
    valid_from = serializers.DateTimeField()
    valid_to = serializers.DateTimeField()
    vendor_id = serializers.IntegerField(required=False, allow_null=True)


class ItemSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    vendor_id = serializers.IntegerField(required=False, allow_null=True)
    price = serializers.FloatField(min_value=0)
    quantity = serializers.IntegerField(min_value=1)


class VoucherApplySerializer(serializers.Serializer):
    code = serializers.CharField(max_length=50)
    order_total = serializers.FloatField(min_value=0)
    items = ItemSerializer(many=True, required=False, default=[])


class VoucherApplyMultipleSerializer(serializers.Serializer):
    codes = serializers.ListField(child=serializers.CharField(max_length=50))
    order_total = serializers.FloatField(min_value=0)
    items = ItemSerializer(many=True, required=False, default=[])



class VoucherUseSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=50)
    user_id = serializers.IntegerField()
    order_id = serializers.IntegerField()


class VoucherUsageSerializer(serializers.ModelSerializer):
    voucher_code = serializers.CharField(source='voucher.code', read_only=True)

    class Meta:
        model = VoucherUsage
        fields = ['id', 'voucher_code', 'user_id', 'order_id', 'used_at']
