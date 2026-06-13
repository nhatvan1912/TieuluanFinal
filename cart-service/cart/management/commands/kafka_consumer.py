import json
import logging
import os
import time
from django.core.management.base import BaseCommand
from kafka import KafkaConsumer
from cart.models import CartItem
from django.db import transaction

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Chạy Kafka Consumer cho Cart Service (Lắng nghe cập nhật giá sản phẩm)'

    def handle(self, *args, **options):
        bootstrap_servers = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:9092')
        topics = ['product.price_updated']

        self.stdout.write(self.style.WARNING(f"Connecting to Kafka at {bootstrap_servers}..."))
        
        consumer = None
        for attempt in range(10):
            try:
                consumer = KafkaConsumer(
                    *topics,
                    bootstrap_servers=bootstrap_servers,
                    group_id='cart_service_group',
                    auto_offset_reset='earliest',
                    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                    enable_auto_commit=True
                )
                break
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Connection attempt {attempt + 1} failed: {e}"))
                time.sleep(5)

        if not consumer:
            self.stdout.write(self.style.ERROR("Could not connect to Kafka. Exiting."))
            return

        self.stdout.write(self.style.SUCCESS(f"Cart Service Kafka Consumer started. Listening to {topics}..."))

        try:
            for message in consumer:
                topic = message.topic
                data = message.value
                logger.info(f"Received event from topic '{topic}': {data}")

                if topic == 'product.price_updated':
                    product_id = data.get('product_id')
                    new_price = data.get('price')

                    if product_id is None or new_price is None:
                        logger.warning(f"Invalid payload: {data}")
                        continue

                    try:
                        # Cập nhật tất cả các CartItem chưa thanh toán có product_id này
                        # (mọi CartItem trong cart_item là chưa thanh toán, vì đã thanh toán thì bị xóa khỏi giỏ)
                        with transaction.atomic():
                            updated_count = CartItem.objects.filter(product_id=product_id).update(price=new_price)
                        logger.info(f"Updated price to {new_price} for {updated_count} cart items of product {product_id}")
                        self.stdout.write(self.style.SUCCESS(
                            f"Updated price to {new_price} for {updated_count} cart items of product {product_id}"
                        ))
                    except Exception as ex:
                        logger.error(f"Failed to update cart items for product {product_id}: {ex}")
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("Kafka consumer stopped by user."))
        except Exception as e:
            logger.error(f"Kafka consumer runtime error: {e}")
        finally:
            if consumer:
                consumer.close()
