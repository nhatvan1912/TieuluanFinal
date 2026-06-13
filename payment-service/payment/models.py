from django.db import models


class Payment(models.Model):
    """
    Payment model theo Chương 2 - Mục 2.7.1
    Status flow: Pending → Processing → Success / Failed
                 Success → Refunded (khi hủy đơn)
    """
    STATUS_CHOICES = [
        ('Pending', 'Đang chờ'),
        ('Processing', 'Đang xử lý'),
        ('Success', 'Thành công'),
        ('Failed', 'Thất bại'),
        ('Refunded', 'Đã hoàn tiền'),
    ]

    METHOD_CHOICES = [
        ('COD', 'Thanh toán khi nhận hàng'),
        ('BANK_TRANSFER', 'Chuyển khoản ngân hàng'),
        ('MOMO', 'Ví MoMo'),
    ]

    order_id = models.IntegerField()
    amount = models.FloatField()
    payment_method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='COD')
    transaction_id = models.CharField(max_length=100, blank=True, default='')
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payment'

    def __str__(self):
        return f"Payment #{self.id} - Order {self.order_id} - {self.status} ({self.payment_method})"


class Wallet(models.Model):
    """
    Ví điện tử lưu trữ số dư của Admin, Vendor, Shipper.
    """
    user_id = models.IntegerField(unique=True, help_text="ID của user (Admin=1, Vendor=...)")
    balance = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'wallet'

    def __str__(self):
        return f"Wallet of User {self.user_id} - Balance: {self.balance}"


class WalletTransaction(models.Model):
    """
    Lịch sử giao dịch của ví điện tử.
    """
    TRANSACTION_TYPES = [
        ('CREDIT', 'Cộng tiền'),
        ('DEBIT', 'Trừ tiền'),
    ]

    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='transactions')
    amount = models.FloatField()
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPES)
    reference_id = models.CharField(max_length=100, blank=True, default='', help_text="Order ID hoặc mã đối soát liên quan")
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'wallet_transaction'

    def __str__(self):
        return f"{self.transaction_type} {self.amount} - {self.wallet.user_id}"
