from django.db import models
from django.utils import timezone


class Voucher(models.Model):
    """
    Voucher / Coupon model.
    Hỗ trợ 2 loại giảm giá: phần trăm (%) và cố định (VNĐ/USD).
    """
    DISCOUNT_TYPE_CHOICES = [
        ('percentage', 'Giảm theo %'),
        ('fixed', 'Giảm cố định'),
    ]

    code = models.CharField(max_length=50, unique=True, db_index=True)
    description = models.TextField(blank=True, default='')
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPE_CHOICES)
    discount_value = models.FloatField(help_text='Giá trị giảm (% hoặc số tiền)')
    min_order_amount = models.FloatField(default=0, help_text='Đơn tối thiểu để áp dụng')
    max_discount = models.FloatField(
        null=True, blank=True,
        help_text='Giới hạn giảm tối đa (chỉ cho percentage)'
    )
    usage_limit = models.IntegerField(default=100, help_text='Số lần sử dụng tối đa')
    used_count = models.IntegerField(default=0)
    max_per_user = models.IntegerField(default=1, help_text='Số lần 1 user dùng được')
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    vendor_id = models.IntegerField(null=True, blank=True, help_text='ID của vendor sở hữu')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'voucher'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.code} — {self.discount_type} {self.discount_value}"

    @property
    def is_valid(self):
        """Kiểm tra voucher còn hiệu lực không."""
        now = timezone.now()
        return (
            self.is_active
            and self.valid_from <= now <= self.valid_to
            and self.used_count < self.usage_limit
        )

    def calculate_discount(self, order_total):
        """Tính số tiền được giảm."""
        if order_total < self.min_order_amount:
            return 0

        if self.discount_type == 'percentage':
            discount = order_total * (self.discount_value / 100)
            if self.max_discount:
                discount = min(discount, self.max_discount)
        else:
            discount = self.discount_value

        return min(discount, order_total)  # Không giảm quá tổng đơn


class VoucherUsage(models.Model):
    """Track lịch sử sử dụng voucher."""
    voucher = models.ForeignKey(Voucher, on_delete=models.CASCADE, related_name='usages')
    user_id = models.IntegerField()
    order_id = models.IntegerField(null=True, blank=True)
    used_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'voucher_usage'
        ordering = ['-used_at']

    def __str__(self):
        return f"User {self.user_id} used {self.voucher.code} on order {self.order_id}"
