from django.db import models


class Notification(models.Model):
    """
    Notification model — lưu trữ tất cả notification đã gửi.
    """
    TYPE_CHOICES = [
        ('order_created', 'Đơn hàng mới'),
        ('order_cancelled', 'Đơn hàng đã hủy'),
        ('payment_success', 'Thanh toán thành công'),
        ('shipping_update', 'Cập nhật giao hàng'),
        ('system', 'Thông báo hệ thống'),
    ]

    CHANNEL_CHOICES = [
        ('email', 'Email'),
        ('in_app', 'In-App'),
        ('both', 'Email + In-App'),
    ]

    user_id = models.IntegerField(db_index=True)
    email = models.EmailField(blank=True, default='')
    notification_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    channel = models.CharField(max_length=10, choices=CHANNEL_CHOICES, default='both')
    title = models.CharField(max_length=255)
    message = models.TextField()
    metadata = models.JSONField(default=dict, blank=True, help_text='Extra data (order_id, etc.)')
    is_read = models.BooleanField(default=False)
    email_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notification'
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.notification_type}] {self.title} → user {self.user_id}"
