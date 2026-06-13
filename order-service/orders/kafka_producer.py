"""
Kafka Producer — Gửi events đến Kafka topics VIA Outbox Pattern.

THAY ĐỔI (Outbox Pattern):
- Trước: Gọi trực tiếp KafkaProducer API → Nếu Kafka lỗi, event bị mất.
- Sau:   Ghi event vào bảng outbox_event trong DB → Background worker (outbox_publisher)
         sẽ đọc và publish lên Kafka. Đảm bảo At-Least-Once Delivery.

QUAN TRỌNG: Hàm send_event() PHẢI được gọi bên trong DB transaction
cùng với dữ liệu nghiệp vụ để đảm bảo atomicity.

Usage:
    from django.db import transaction
    with transaction.atomic():
        order = Order.objects.create(...)
        send_event('order.created', {'order_id': order.id, ...})
"""
import json
import logging

logger = logging.getLogger(__name__)


def send_event(topic, data):
    """
    Ghi event vào bảng OutboxEvent trong DB.
    PHẢI được gọi bên trong DB transaction (transaction.atomic()).
    Event sẽ được outbox_publisher background worker publish lên Kafka.

    Args:
        topic: Kafka topic name (e.g. 'order.created', 'order.paid')
        data:  Event payload (dict, sẽ được serialize thành JSON)

    Returns:
        OutboxEvent instance nếu thành công, None nếu thất bại.
    """
    try:
        from orders.outbox import OutboxEvent
        event = OutboxEvent.objects.create(
            topic=topic,
            payload=data,
            status='PENDING',
        )
        logger.info(f"Outbox event created: #{event.id} — {topic}")
        return event
    except Exception as e:
        logger.error(f"Failed to create outbox event for {topic}: {e}")
        return None
