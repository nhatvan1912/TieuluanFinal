from rest_framework import serializers
from .models import Review, ReviewReply


class ReviewReplySerializer(serializers.ModelSerializer):
    class Meta:
        model = ReviewReply
        fields = ['id', 'user_id', 'username', 'message', 'created_at']


class ReviewSerializer(serializers.ModelSerializer):
    replies = ReviewReplySerializer(many=True, read_only=True)

    class Meta:
        model = Review
        fields = [
            'id', 'user_id', 'username', 'product_id', 'order_id',
            'rating', 'comment', 'is_active',
            'created_at', 'updated_at', 'replies',
        ]


class ReviewCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    order_id = serializers.IntegerField(required=False, allow_null=True)
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(required=False, default='', allow_blank=True)


class ReviewReplyCreateSerializer(serializers.Serializer):
    message = serializers.CharField()
