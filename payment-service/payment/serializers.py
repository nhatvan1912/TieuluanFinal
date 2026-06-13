from rest_framework import serializers
from .models import Payment, Wallet, WalletTransaction


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            'id', 'order_id', 'amount', 'payment_method',
            'transaction_id', 'status', 'created_at', 'updated_at',
        ]


class PaymentCreateSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    amount = serializers.FloatField()
    payment_method = serializers.ChoiceField(
        choices=['COD', 'BANK_TRANSFER', 'MOMO'],
        default='COD',
        required=False,
    )


class RefundSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()


class WalletTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WalletTransaction
        fields = ['id', 'amount', 'transaction_type', 'reference_id', 'description', 'created_at']


class WalletSerializer(serializers.ModelSerializer):
    transactions = WalletTransactionSerializer(many=True, read_only=True)

    class Meta:
        model = Wallet
        fields = ['id', 'user_id', 'balance', 'updated_at', 'transactions']


class OrderSettlementSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    vendor_id = serializers.IntegerField(required=False, allow_null=True)
    final_price = serializers.FloatField()

