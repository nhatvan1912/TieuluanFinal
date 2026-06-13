"""
Kafka Consumer — Management command chạy background cho Shipping Service.
Lắng nghe topic 'order.paid' để tự động tạo shipment khi đơn hàng được thanh toán.

Luồng Event-Driven:
  1. order-service tạo order + thanh toán thành công
  2. order-service ghi event 'order.paid' vào Outbox
  3. outbox_publisher publish event lên Kafka
  4. Consumer này nhận event → tạo Shipment → chạy webhook giả lập
  5. Sau khi delivered, ghi event 'shipment.delivered' vào Outbox

Usage: python manage.py kafka_consumer
"""
import json
import time
import random
import logging
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Start Kafka consumer for shipping events (listens to order.paid)'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting Shipping Kafka Consumer...'))

        consumer = None
        for attempt in range(30):
            try:
                from confluent_kafka import Consumer, KafkaError
                import os

                conf = {
                    'bootstrap.servers': os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:9092'),
                    'group.id': 'shipping_service_group',
                    'auto.offset.reset': 'earliest',
                }
                consumer = Consumer(conf)
                topics = ['order.paid']
                consumer.subscribe(topics)

                self.stdout.write(self.style.SUCCESS(
                    f'Connected to Kafka. Listening on topics: {topics}'
                ))
                break
            except Exception as e:
                self.stdout.write(
                    f'Waiting for Kafka... ({attempt + 1}/30) — {e}'
                )
                time.sleep(3)

        if consumer is None:
            self.stdout.write(self.style.ERROR(
                'Failed to connect to Kafka after 30 attempts'
            ))
            return

        # Main consumer loop
        try:
            while True:
                msg = consumer.poll(timeout=1.0)
                if msg is None:
                    continue
                if msg.error():
                    from confluent_kafka import KafkaError
                    if msg.error().code() == KafkaError._PARTITION_EOF:
                        continue
                    else:
                        logger.error(f'Consumer error: {msg.error()}')
                        break

                topic = msg.topic()
                try:
                    data = json.loads(msg.value().decode('utf-8'))
                    self._process_message(topic, data)
                except json.JSONDecodeError:
                    logger.error('Failed to decode Kafka message')
                except Exception as e:
                    logger.error(f'Error processing message: {e}')

        except KeyboardInterrupt:
            pass
        finally:
            consumer.close()

    def _process_message(self, topic, data):
        """Process a single Kafka message."""
        logger.info(f'Received event: {topic} — {json.dumps(data, default=str)[:200]}')

        if topic == 'order.paid':
            self._handle_order_paid(data)

    def _handle_order_paid(self, data):
        """
        Xử lý event order.paid — tạo Shipment và chạy webhook giả lập.
        Thay thế luồng HTTP đồng bộ cũ từ order-service.
        """
        from shipping.models import Shipment
        from shipping.kafka_producer import send_event

        order_id = data.get('order_id')
        shipping_address = data.get('shipping_address', 'Chưa cung cấp địa chỉ')
        sub_orders = data.get('sub_orders', [])

        if not order_id:
            logger.error('Missing order_id in order.paid event')
            return

        # Determine which orders need shipments
        if sub_orders:
            # Multi-vendor: tạo shipment cho từng sub-order
            orders_to_ship = sub_orders
        else:
            # Single vendor: tạo shipment cho order chính
            orders_to_ship = [{
                'order_id': order_id,
                'vendor_id': data.get('vendor_id'),
                'shipping_address': shipping_address,
            }]

        for order_info in orders_to_ship:
            sub_order_id = order_info.get('order_id', order_id)
            vendor_id = order_info.get('vendor_id')
            address = order_info.get('shipping_address', shipping_address)

            # Skip nếu shipment đã tồn tại
            if Shipment.objects.filter(order_id=sub_order_id).exists():
                logger.info(f'Shipment already exists for order {sub_order_id}, skipping')
                continue

            try:
                with transaction.atomic():
                    # ── Tạo Shipment ──
                    shipping_fee = round(random.uniform(15000, 50000), 0)
                    shipment = Shipment.objects.create(
                        order_id=sub_order_id,
                        vendor_id=vendor_id,
                        address=address,
                        status='Processing',
                        shipping_fee=shipping_fee,
                        estimated_delivery=timezone.now().date() + timedelta(
                            days=random.randint(2, 7)
                        ),
                    )

                    self.stdout.write(self.style.SUCCESS(
                        f'Created shipment #{shipment.id} for order {sub_order_id}'
                    ))

                    # ── Giả lập webhook: tự động chuyển trạng thái ──
                    # Processing → Picked_up → In_transit → Delivered
                    shipment.status = 'Picked_up'
                    shipment.shipped_at = timezone.now()
                    shipment.save()

                    shipment.status = 'In_transit'
                    shipment.save()

                    shipment.status = 'Delivered'
                    shipment.delivered_at = timezone.now()
                    shipment.save()

                    # ── Ghi event shipment.delivered vào Outbox ──
                    send_event('shipment.delivered', {
                        'order_id': sub_order_id,
                        'shipment_id': shipment.id,
                        'tracking_number': shipment.tracking_number,
                        'status': 'Delivered',
                    })

                    self.stdout.write(self.style.SUCCESS(
                        f'Shipment #{shipment.id} delivered (webhook simulated). '
                        f'Event shipment.delivered queued in Outbox.'
                    ))

            except Exception as e:
                logger.error(
                    f'Failed to create/process shipment for order {sub_order_id}: {e}'
                )
