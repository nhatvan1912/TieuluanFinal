import uuid
from django.db import models


class Shipment(models.Model):
    """
    Shipment model theo Chương 2 - Mục 2.8.1
    Status flow: Processing → Picked_up → In_transit → Delivered
    """
    STATUS_CHOICES = [
        ('Processing', 'Đang xử lý'),
        ('Picked_up', 'Đã lấy hàng'),
        ('In_transit', 'Đang vận chuyển'),
        ('Delivered', 'Đã giao hàng'),
        ('Cancelled', 'Đã hủy'),
    ]

    order_id = models.IntegerField(unique=True)
    vendor_id = models.IntegerField(null=True, blank=True, help_text='Vendor who ships this order')
    address = models.TextField()
    tracking_number = models.CharField(max_length=50, blank=True, default='')
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='Processing')
    shipping_fee = models.FloatField(default=0, help_text='Phí vận chuyển')
    estimated_delivery = models.DateField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'shipment'

    def __str__(self):
        return f"Shipment #{self.id} - Order {self.order_id} - {self.status}"

    def save(self, *args, **kwargs):
        if not self.tracking_number:
            self.tracking_number = f"VN{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)
