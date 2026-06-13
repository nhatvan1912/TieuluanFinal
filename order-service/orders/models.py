from django.db import models
from .outbox import OutboxEvent


class Order(models.Model):
    """
    Order model theo Chương 2 - Mục 2.6.1
    Hỗ trợ Parent/Sub Order cho Multi-Vendor:
      - Parent Order: đơn hàng gốc chứa toàn bộ thông tin thanh toán
      - Sub Order: đơn hàng con, mỗi sub order thuộc 1 vendor
    Status flow: PENDING → CONFIRMED → PAID_AND_PROCESSING → SHIPPING → DELIVERED → COMPLETED
                 PENDING → CANCELLED (nếu hủy)
    """
    STATUS_CHOICES = [
        ('PENDING', 'Chờ xác nhận'),
        ('CONFIRMED', 'Đã xác nhận'),
        ('PAID_AND_PROCESSING', 'Đã thanh toán'),
        ('SHIPPING', 'Đang giao hàng'),
        ('DELIVERED', 'Đã giao hàng'),
        ('COMPLETED', 'Hoàn thành'),
        ('CANCELLED', 'Đã hủy'),
        ('PAYMENT_FAILED', 'Thanh toán thất bại'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('COD', 'Thanh toán khi nhận hàng'),
        ('BANK_TRANSFER', 'Chuyển khoản ngân hàng'),
        ('MOMO', 'Ví MoMo'),
    ]

    user_id = models.IntegerField()
    total_price = models.FloatField()
    discount_amount = models.FloatField(default=0)
    final_price = models.FloatField(default=0)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='PENDING')
    shipping_address = models.TextField(default='')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='COD')
    note = models.TextField(blank=True, default='')

    # Multi-vendor: Parent/Sub Order support
    parent_order = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.CASCADE,
        related_name='sub_orders',
        help_text='If set, this is a sub-order belonging to a parent order'
    )
    vendor_id = models.IntegerField(null=True, blank=True, help_text='Vendor who fulfills this sub-order')
    is_parent = models.BooleanField(default=False, help_text='True if this is a parent order with sub-orders')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orders'

    def __str__(self):
        prefix = "[PARENT] " if self.is_parent else "[SUB] " if self.parent_order else ""
        return f"{prefix}Order #{self.id} - User {self.user_id} - {self.status}"

    def save(self, *args, **kwargs):
        if not self.final_price:
            self.final_price = self.total_price - self.discount_amount
        super().save(*args, **kwargs)


class OrderItem(models.Model):
    """
    OrderItem model theo Chương 2 - Mục 2.6.1
    Stores snapshot of product info at time of purchase.
    """
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product_id = models.IntegerField()
    product_name = models.CharField(max_length=255, default='')
    product_image = models.CharField(max_length=500, blank=True, default='')
    quantity = models.IntegerField()
    price = models.FloatField(default=0)

    class Meta:
        db_table = 'order_item'

    def __str__(self):
        return f"OrderItem - {self.product_name} x {self.quantity}"

    @property
    def subtotal(self):
        return self.price * self.quantity
