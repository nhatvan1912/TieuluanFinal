"""
Transactional Outbox Pattern — Model cho Order Service.

Event được ghi vào bảng outbox_event CÙNG DB transaction với dữ liệu nghiệp vụ.
Background worker (outbox_publisher) sẽ poll bảng này và publish lên Kafka,
đảm bảo At-Least-Once Delivery và dữ liệu DB luôn đồng bộ với event stream.

Tham khảo: https://microservices.io/patterns/data/transactional-outbox.html
"""
from django.db import models


class OutboxEvent(models.Model):
    """
    Mỗi row đại diện cho 1 event cần được publish lên Kafka.
    Được tạo bên trong DB transaction cùng với dữ liệu nghiệp vụ (Order, OrderItem, ...).
    """
    STATUS_CHOICES = [
        ('PENDING', 'Chờ gửi'),
        ('PUBLISHED', 'Đã gửi'),
        ('FAILED', 'Gửi thất bại'),
    ]

    topic = models.CharField(max_length=100, db_index=True, help_text='Kafka topic name')
    payload = models.JSONField(help_text='Event data (JSON)')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='PENDING', db_index=True
    )
    retry_count = models.IntegerField(default=0)
    max_retries = models.IntegerField(default=5)
    error_message = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'outbox_event'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['status', 'created_at'], name='idx_outbox_status_created'),
        ]

    def __str__(self):
        return f"[{self.status}] {self.topic} — #{self.id}"
