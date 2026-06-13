"""
Email Service — Gửi email qua Gmail SMTP.
Cấu hình: EMAIL_HOST_USER và EMAIL_HOST_PASSWORD trong settings.py / env vars.
"""
import logging
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_notification_email(to_email, subject, message):
    """
    Gửi email notification.
    Returns True nếu gửi thành công, False nếu thất bại.
    """
    if not to_email:
        logger.warning("No email address provided, skipping email send")
        return False

    if not settings.EMAIL_HOST_USER:
        logger.warning("EMAIL_HOST_USER not configured, skipping email send")
        return False

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[to_email],
            fail_silently=False,
        )
        logger.info(f"Email sent to {to_email}: {subject}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        return False


# ── Email Templates ──

def build_order_created_email(data):
    """Build email content for order created event."""
    order_id = data.get('order_id', 'N/A')
    total = data.get('total_price', 0)
    return {
        'subject': f'[PhucArtisan] Đơn hàng #{order_id} đã được tạo',
        'message': (
            f"Xin chào!\n\n"
            f"Đơn hàng #{order_id} của bạn đã được tạo thành công.\n"
            f"Tổng tiền: ${total}\n"
            f"Phương thức thanh toán: {data.get('payment_method', 'COD')}\n\n"
            f"Chúng tôi sẽ thông báo khi đơn hàng được xử lý.\n\n"
            f"Trân trọng,\nPhucArtisan E-Commerce"
        ),
    }


def build_order_cancelled_email(data):
    """Build email content for order cancelled event."""
    order_id = data.get('order_id', 'N/A')
    return {
        'subject': f'[PhucArtisan] Đơn hàng #{order_id} đã bị hủy',
        'message': (
            f"Xin chào!\n\n"
            f"Đơn hàng #{order_id} của bạn đã được hủy thành công.\n"
            f"Nếu đã thanh toán, tiền sẽ được hoàn lại trong 3-5 ngày.\n\n"
            f"Trân trọng,\nPhucArtisan E-Commerce"
        ),
    }


def build_payment_success_email(data):
    """Build email content for payment success event."""
    order_id = data.get('order_id', 'N/A')
    amount = data.get('amount', 0)
    transaction_id = data.get('transaction_id', 'N/A')
    return {
        'subject': f'[PhucArtisan] Thanh toán thành công — Đơn #{order_id}',
        'message': (
            f"Xin chào!\n\n"
            f"Thanh toán cho đơn hàng #{order_id} đã thành công.\n"
            f"Số tiền: ${amount}\n"
            f"Mã giao dịch: {transaction_id}\n\n"
            f"Đơn hàng đang được chuẩn bị giao.\n\n"
            f"Trân trọng,\nPhucArtisan E-Commerce"
        ),
    }


def build_shipping_update_email(data):
    """Build email content for shipping status update event."""
    order_id = data.get('order_id', 'N/A')
    status = data.get('status', 'Unknown')
    tracking = data.get('tracking_number', 'N/A')

    status_messages = {
        'Picked_up': 'Đơn hàng đã được lấy từ kho',
        'In_transit': 'Đơn hàng đang trên đường giao đến bạn',
        'Delivered': 'Đơn hàng đã được giao thành công',
    }

    return {
        'subject': f'[PhucArtisan] Cập nhật giao hàng — Đơn #{order_id}',
        'message': (
            f"Xin chào!\n\n"
            f"Đơn hàng #{order_id} có cập nhật mới:\n"
            f"Trạng thái: {status_messages.get(status, status)}\n"
            f"Mã vận đơn: {tracking}\n\n"
            f"Trân trọng,\nPhucArtisan E-Commerce"
        ),
    }


EMAIL_BUILDERS = {
    'order.created': build_order_created_email,
    'order.cancelled': build_order_cancelled_email,
    'payment.success': build_payment_success_email,
    'shipping.status_changed': build_shipping_update_email,
}
