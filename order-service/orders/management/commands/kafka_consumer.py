import json
import logging
from django.core.management.base import BaseCommand
from confluent_kafka import Consumer, KafkaError
from django.conf import settings
from orders.models import Order
from django.db import transaction
import os
import requests

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Chạy Kafka Consumer cho Order Service (Lắng nghe sự kiện webhook)'

    def handle(self, *args, **kwargs):
        conf = {
            'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS,
            'group.id': 'order_service_group',
            'auto.offset.reset': 'earliest',
        }

        consumer = Consumer(conf)
        
        # Subscribe to shipment topics
        topics = ['shipment.delivered']
        consumer.subscribe(topics)
        
        self.stdout.write(self.style.SUCCESS(f"Order Service Kafka Consumer started. Listening to {topics}..."))

        try:
            while True:
                msg = consumer.poll(timeout=1.0)
                if msg is None:
                    continue
                if msg.error():
                    if msg.error().code() == KafkaError._PARTITION_EOF:
                        continue
                    else:
                        logger.error(f"Consumer error: {msg.error()}")
                        break

                topic = msg.topic()
                value = msg.value().decode('utf-8')
                try:
                    data = json.loads(value)
                    self.process_message(topic, data)
                except json.JSONDecodeError:
                    logger.error("Failed to decode message.")
                except Exception as e:
                    logger.error(f"Error processing message: {str(e)}")
        except KeyboardInterrupt:
            pass
        finally:
            consumer.close()

    def process_message(self, topic, data):
        """
        Xử lý sự kiện từ Kafka.
        """
        logger.info(f"Received from {topic}: {data}")
        
        if topic == 'shipment.delivered':
            order_id = data.get('order_id')
            if not order_id:
                logger.error("Missing order_id in shipment.delivered event")
                return

            try:
                # Tìm order. Do webhook trả về order_id là string hoặc int.
                order = Order.objects.get(id=order_id)
            except Order.DoesNotExist:
                logger.error(f"Order {order_id} không tồn tại.")
                return

            old_status = order.status
            new_status = 'DELIVERED'

            if old_status in ['DELIVERED', 'COMPLETED']:
                logger.info(f"Order {order_id} đã ở trạng thái {old_status}.")
                return

            with transaction.atomic():
                order.status = new_status
                order.save(update_fields=['status', 'updated_at'])

                # Sync sub-orders status if this is a parent order
                if order.is_parent:
                    order.sub_orders.all().update(status=new_status)

            logger.info(f"Đã cập nhật trạng thái Order {order_id} thành DELIVERED qua Kafka.")

            # Kích hoạt thanh toán (Settlement)
            self._call_settlement(order)

    def _call_settlement(self, order):
        """
        Gọi qua payment-service để chia tiền.
        Logic cũ nằm ở OrderStatusUpdateView, giờ chuyển vào đây.
        """
        # Nếu order là parent, gọi settlement cho từng sub-order
        orders_to_settle = order.sub_orders.all() if order.is_parent else [order]
        
        payment_url = os.environ.get('PAYMENT_SERVICE_URL', 'http://payment-service:8000')
        service_api_key = os.environ.get('SERVICE_API_KEY', 'internal-service-key-2026')
        
        for o in orders_to_settle:
            try:
                resp = requests.post(
                    f"{payment_url}/api/payment/settle",
                    headers={
                        'X-Service-Key': service_api_key,
                        'Content-Type': 'application/json'
                    },
                    json={
                        'order_id': o.id,
                        'vendor_id': o.vendor_id,
                        'final_price': o.final_price,
                    },
                    timeout=5
                )
                if resp.status_code == 200:
                    logger.info(f"Settled order {o.id} successfully.")
                else:
                    logger.error(f"Settlement failed for order {o.id}: {resp.text}")
            except Exception as e:
                logger.error(f"Error calling payment-service for order {o.id}: {str(e)}")
