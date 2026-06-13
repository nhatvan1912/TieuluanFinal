from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            'id', 'user_id', 'email', 'notification_type', 'channel',
            'title', 'message', 'metadata', 'is_read', 'email_sent',
            'created_at',
        ]
