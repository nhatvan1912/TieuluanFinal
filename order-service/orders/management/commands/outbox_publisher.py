"""
Outbox Publisher — Management command chạy background.
Poll bảng outbox_event mỗi giây và publish các event PENDING lên Kafka.

Usage: python manage.py outbox_publisher
Chạy trong entrypoint.sh cùng với kafka_consumer.
"""
import time
import json
import logging
from datetime import datetime

from django.core.management.base import BaseCommand
from django.utils import timezone

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Poll outbox_event table and publish pending events to Kafka'

    def add_arguments(self, parser):
        parser.add_argument(
            '--poll-interval', type=float, default=1.0,
            help='Seconds between polling cycles (default: 1.0)'
        )
        parser.add_argument(
            '--batch-size', type=int, default=50,
            help='Max events to process per cycle (default: 50)'
        )

    def handle(self, *args, **options):
        poll_interval = options['poll_interval']
        batch_size = options['batch_size']

        self.stdout.write(self.style.SUCCESS(
            f'Outbox Publisher started (poll={poll_interval}s, batch={batch_size})'
        ))

        producer = None
        while True:
            try:
                if producer is None:
                    producer = self._create_producer()

                if producer is not None:
                    self._process_batch(producer, batch_size)

            except Exception as e:
                logger.error(f'Outbox publisher error: {e}')
                producer = None  # Reset producer on error
                time.sleep(5)    # Wait before retry
                continue

            time.sleep(poll_interval)

    def _create_producer(self):
        """Lazy-create Kafka producer with retry."""
        import os
        try:
            from kafka import KafkaProducer
            bootstrap_servers = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:9092')
            producer = KafkaProducer(
                bootstrap_servers=bootstrap_servers,
                value_serializer=lambda v: json.dumps(v, default=str).encode('utf-8'),
                retries=3,
                acks='all',
            )
            self.stdout.write(self.style.SUCCESS(
                f'Kafka producer connected to {bootstrap_servers}'
            ))
            return producer
        except Exception as e:
            logger.warning(f'Cannot connect to Kafka: {e}')
            return None

    def _process_batch(self, producer, batch_size):
        """Process a batch of pending outbox events."""
        from orders.outbox import OutboxEvent

        pending_events = OutboxEvent.objects.filter(
            status='PENDING'
        ).order_by('created_at')[:batch_size]

        for event in pending_events:
            try:
                # Publish to Kafka
                future = producer.send(event.topic, value=event.payload)
                producer.flush(timeout=5)

                # Mark as published
                event.status = 'PUBLISHED'
                event.published_at = timezone.now()
                event.save(update_fields=['status', 'published_at'])

                logger.info(f'Published outbox event #{event.id}: {event.topic}')

            except Exception as e:
                event.retry_count += 1
                event.error_message = str(e)

                if event.retry_count >= event.max_retries:
                    event.status = 'FAILED'
                    logger.error(
                        f'Outbox event #{event.id} permanently failed after '
                        f'{event.max_retries} retries: {e}'
                    )
                else:
                    logger.warning(
                        f'Outbox event #{event.id} retry {event.retry_count}'
                        f'/{event.max_retries}: {e}'
                    )

                event.save(update_fields=['retry_count', 'error_message', 'status'])
