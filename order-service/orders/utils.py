import os
import logging
import requests as http_requests

logger = logging.getLogger(__name__)

SERVICE_API_KEY = os.getenv('SERVICE_API_KEY', 'internal-service-key-2026')
SERVICE_HEADERS = {'X-Service-Key': SERVICE_API_KEY, 'Content-Type': 'application/json'}

PRODUCT_SERVICE_URL = os.getenv('PRODUCT_SERVICE_URL', 'http://product-service:8002')
PAYMENT_SERVICE_URL = os.getenv('PAYMENT_SERVICE_URL', 'http://payment-service:8003')
SHIPPING_SERVICE_URL = os.getenv('SHIPPING_SERVICE_URL', 'http://shipping-service:8006')
CART_SERVICE_URL = os.getenv('CART_SERVICE_URL', 'http://cart-service:8004')
VOUCHER_SERVICE_URL = os.getenv('VOUCHER_SERVICE_URL', 'http://voucher-service:8010')


def _call_service(method, url, json=None, timeout=5):
    """Helper for inter-service HTTP calls with error handling."""
    try:
        resp = http_requests.request(method, url, json=json, headers=SERVICE_HEADERS, timeout=timeout)
        return resp
    except Exception as e:
        logger.error(f"Service call failed: {method} {url} — {e}")
        return None
