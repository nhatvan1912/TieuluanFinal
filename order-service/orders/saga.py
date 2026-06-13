"""
Saga Pattern — Compensating transactions helpers.
Giúp hoàn trả dữ liệu (rollback) khi có lỗi trong quá trình phân tán (distributed transaction).
"""
import logging
from .utils import _call_service, PRODUCT_SERVICE_URL, VOUCHER_SERVICE_URL

logger = logging.getLogger(__name__)


def compensate_stock(items_data):
    """
    Saga Compensation: Hoàn trả số lượng sản phẩm (restore stock).
    Gọi API BulkRestoreStock của product-service.
    """
    if not items_data:
        return
    
    bulk_items = [{'product_id': item['product_id'], 'quantity': item['quantity']} for item in items_data]
    try:
        resp = _call_service(
            'POST',
            f"{PRODUCT_SERVICE_URL}/api/products/bulk-restore-stock",
            json={'items': bulk_items}
        )
        if resp and resp.status_code == 200:
            logger.info("Stock compensated successfully.")
        else:
            logger.error(f"Failed to compensate stock. Status: {resp.status_code if resp else 'None'}")
    except Exception as e:
        logger.error(f"Error during stock compensation: {e}")


def compensate_voucher(voucher_code, order_id):
    """
    Saga Compensation: Release voucher(s).
    Hỗ trợ cả chuỗi mã voucher đơn lẻ hoặc danh sách các mã voucher.
    """
    if not voucher_code:
        return

    codes = [voucher_code] if isinstance(voucher_code, str) else voucher_code
    
    for code in codes:
        if not code:
            continue
        try:
            resp = _call_service(
                'POST',
                f"{VOUCHER_SERVICE_URL}/api/vouchers/release",
                json={'code': code, 'order_id': order_id}
            )
            if resp and resp.status_code == 200:
                logger.info(f"Voucher {code} compensated (released) successfully.")
            else:
                logger.error(f"Failed to compensate voucher {code}.")
        except Exception as e:
            logger.error(f"Error during voucher compensation for {code}: {e}")


def compensate_order(order, sub_orders, status='PAYMENT_FAILED'):
    """
    Cập nhật trạng thái order và sub_orders thành failed.
    """
    order.status = status
    order.save()
    for sub in sub_orders:
        sub.status = status
        sub.save()
    logger.info(f"Order #{order.id} marked as {status}.")
