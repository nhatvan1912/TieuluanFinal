import json
import logging
import os
from kafka import KafkaProducer

logger = logging.getLogger(__name__)

_producer = None

def get_producer():
    global _producer
    if _producer is None:
        try:
            bootstrap_servers = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:9092')
            _producer = KafkaProducer(
                bootstrap_servers=bootstrap_servers,
                value_serializer=lambda v: json.dumps(v, default=str).encode('utf-8'),
                retries=3,
                acks='all',
            )
            logger.info(f"Kafka producer connected to {bootstrap_servers}")
        except Exception as e:
            logger.error(f"Failed to connect to Kafka producer: {e}")
    return _producer

def publish_price_update(product_id, new_price):
    try:
        producer = get_producer()
        if producer:
            event_data = {
                'product_id': product_id,
                'price': new_price
            }
            producer.send('product.price_updated', value=event_data)
            producer.flush(timeout=5)
            logger.info(f"Published product price update to Kafka: product_id={product_id}, price={new_price}")
        else:
            logger.warning("Kafka producer not initialized, skipping publish.")
    except Exception as e:
        logger.error(f"Error publishing price update to Kafka: {e}")
