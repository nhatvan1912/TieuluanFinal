"""
Kafka Consumer — Management command chạy background.
Lắng nghe các topics: order.created, order.cancelled, payment.success, shipping.status_changed
Khi nhận được message → tạo Notification + gửi email qua Gmail.

Usage: python manage.py kafka_consumer
"""
import json
import time
import logging
from django.core.management.base import BaseCommand
from django.conf import settings

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Start Kafka consumer for notification events'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting Kafka consumer...'))

        # Retry connection to Kafka (it may not be ready yet)
        consumer = None
        for attempt in range(30):
            try:
                from kafka import KafkaConsumer
                consumer = KafkaConsumer(
                    *settings.KAFKA_TOPICS,
                    bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                    group_id=settings.KAFKA_CONSUMER_GROUP,
                    auto_offset_reset='latest',
                    enable_auto_commit=True,
                    value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                    consumer_timeout_ms=1000,  # Poll timeout
                )
                self.stdout.write(self.style.SUCCESS(
                    f'Connected to Kafka at {settings.KAFKA_BOOTSTRAP_SERVERS}'
                ))
                break
            except Exception as e:
                self.stdout.write(
                    f'Waiting for Kafka... ({attempt + 1}/30) — {e}'
                )
                time.sleep(3)

        if consumer is None:
            self.stdout.write(self.style.ERROR('Failed to connect to Kafka after 30 attempts'))
            return

        self.stdout.write(self.style.SUCCESS(
            f'Listening on topics: {", ".join(settings.KAFKA_TOPICS)}'
        ))

        # Main consumer loop
        while True:
            try:
                for message in consumer:
                    self._process_message(message)
            except Exception as e:
                logger.error(f'Kafka consumer error: {e}')
                time.sleep(5)

    def _process_message(self, message):
        """Process a single Kafka message."""
        topic = message.topic
        data = message.value
        self.stdout.write(f'Received event: {topic} — {json.dumps(data, default=str)[:200]}')

        try:
            from notifications.models import Notification
            from notifications.email_service import (
                send_notification_email, EMAIL_BUILDERS
            )

            # Map topic → notification type
            type_map = {
                'order.created': 'order_created',
                'order.cancelled': 'order_cancelled',
                'payment.success': 'payment_success',
                'shipping.status_changed': 'shipping_update',
            }

            notification_type = type_map.get(topic, 'system')
            email_builder = EMAIL_BUILDERS.get(topic)

            if email_builder:
                email_data = email_builder(data)
                title = email_data['subject']
                body = email_data['message']
            else:
                title = f'Notification: {topic}'
                body = json.dumps(data, default=str)

            user_email = data.get('email', '')

            # 1. Save notification to DB
            notification = Notification.objects.create(
                user_id=data.get('user_id', 0),
                email=user_email,
                notification_type=notification_type,
                channel='both',
                title=title,
                message=body,
                metadata=data,
            )

            # 2. Send email
            if user_email and email_builder:
                success = send_notification_email(user_email, title, body)
                if success:
                    notification.email_sent = True
                    notification.save(update_fields=['email_sent'])

            self.stdout.write(self.style.SUCCESS(
                f'Processed: [{notification_type}] → user {data.get("user_id", "?")} '
                f'(email_sent={notification.email_sent})'
            ))

        except Exception as e:
            logger.error(f'Error processing message from {topic}: {e}')
            self.stdout.write(self.style.ERROR(f'Error: {e}'))
