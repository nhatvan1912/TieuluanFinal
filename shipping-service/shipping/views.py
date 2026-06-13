import os
import random
import logging
from datetime import timedelta

import requests as http_requests
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Shipment
from .serializers import (
    ShipmentSerializer, ShipmentCreateSerializer,
    ShipmentStatusUpdateSerializer, ShippingFeeCalculateSerializer,
    WebhookSimulateSerializer,
)
from .jwt_auth import IsAuthenticated, IsStaffOrAdmin
from .kafka_producer import send_event

logger = logging.getLogger(__name__)

SERVICE_API_KEY = os.getenv('SERVICE_API_KEY', 'internal-service-key-2026')
SERVICE_HEADERS = {'X-Service-Key': SERVICE_API_KEY, 'Content-Type': 'application/json'}
ORDER_SERVICE_URL = os.getenv('ORDER_SERVICE_URL', 'http://order-service:8001')


def _call_service(method, url, json=None, timeout=5):
    """Helper for inter-service HTTP calls."""
    try:
        resp = http_requests.request(method, url, json=json, headers=SERVICE_HEADERS, timeout=timeout)
        return resp
    except Exception as e:
        logger.error(f"Service call failed: {method} {url} — {e}")
        return None


class ShipmentCreateView(APIView):
    """POST /api/shipping/create - Tạo shipment (Chương 2 - 2.8.3)"""
    permission_classes = [IsStaffOrAdmin]

    def post(self, request):
        serializer = ShipmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order_id = serializer.validated_data['order_id']
        address = serializer.validated_data['address']
        vendor_id = serializer.validated_data.get('vendor_id')

        if Shipment.objects.filter(order_id=order_id).exists():
            return Response(
                {"detail": f"Shipment đã tồn tại cho order {order_id}"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Tính phí ship giả lập
        shipping_fee = round(random.uniform(15000, 50000), 0)

        shipment = Shipment.objects.create(
            order_id=order_id,
            vendor_id=vendor_id,
            address=address,
            status='Processing',
            shipping_fee=shipping_fee,
            estimated_delivery=timezone.now().date() + timedelta(days=random.randint(2, 7)),
        )
        return Response(ShipmentSerializer(shipment).data, status=status.HTTP_201_CREATED)


class ShipmentStatusView(APIView):
    """
    GET /api/shipping/status?order_id=X - Kiểm tra trạng thái
    PUT /api/shipping/status?order_id=X - Cập nhật trạng thái giao hàng
    """

    def get_permissions(self):
        if self.request.method == 'PUT':
            return [IsStaffOrAdmin()]
        return [IsAuthenticated()]

    def get(self, request):
        order_id = request.query_params.get('order_id')
        if not order_id:
            return Response({"detail": "Cần truyền order_id"}, status=status.HTTP_400_BAD_REQUEST)
        shipment = Shipment.objects.filter(order_id=order_id).first()
        if not shipment:
            return Response(
                {"detail": f"Không tìm thấy shipment cho order {order_id}"},
                status=status.HTTP_404_NOT_FOUND
            )
        return Response(ShipmentSerializer(shipment).data)

    def put(self, request):
        """PUT /api/shipping/status?order_id=X - Cập nhật trạng thái giao hàng"""
        order_id = request.query_params.get('order_id')
        serializer = ShipmentStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        shipment = Shipment.objects.filter(order_id=order_id).first()
        if not shipment:
            return Response(
                {"detail": f"Không tìm thấy shipment cho order {order_id}"},
                status=status.HTTP_404_NOT_FOUND
            )

        new_status = serializer.validated_data['status']
        old_status = shipment.status
        shipment.status = new_status

        # Auto-set timestamps
        if new_status == 'Picked_up' and not shipment.shipped_at:
            shipment.shipped_at = timezone.now()
        elif new_status == 'Delivered' and not shipment.delivered_at:
            shipment.delivered_at = timezone.now()

        shipment.save()

        return Response(ShipmentSerializer(shipment).data)


class ShipmentTrackingView(APIView):
    """GET /api/shipping/track?tracking_number=VN... - Tra cứu theo mã vận đơn (public)"""

    def get(self, request):
        tracking = request.query_params.get('tracking_number')
        if not tracking:
            return Response({"detail": "Cần truyền tracking_number"}, status=status.HTTP_400_BAD_REQUEST)
        shipment = Shipment.objects.filter(tracking_number=tracking).first()
        if not shipment:
            return Response({"detail": "Không tìm thấy đơn vận chuyển"}, status=status.HTTP_404_NOT_FOUND)
        return Response(ShipmentSerializer(shipment).data)


class ShipmentListView(APIView):
    """GET /api/shipping/ - Danh sách shipments (staff/admin only)"""
    permission_classes = [IsStaffOrAdmin]

    def get(self, request):
        shipments = Shipment.objects.all().order_by('-created_at')

        # Filter by status
        ship_status = request.query_params.get('status')
        if ship_status:
            shipments = shipments.filter(status=ship_status)

        # Filter by vendor
        vendor_id = request.query_params.get('vendor_id')
        if vendor_id:
            shipments = shipments.filter(vendor_id=vendor_id)

        return Response(ShipmentSerializer(shipments, many=True).data)


class ShippingFeeCalculateView(APIView):
    """
    POST /api/shipping/calculate-fee - Tính phí vận chuyển giả lập
    Trả về phí ship dựa trên khoảng cách + trọng lượng (giả lập).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ShippingFeeCalculateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        weight_kg = serializer.validated_data.get('weight_kg', 1.0)
        quantity = serializer.validated_data.get('quantity', 1)
        origin = serializer.validated_data.get('origin_address', 'Hà Nội')
        destination = serializer.validated_data.get('destination_address', 'TP.HCM')

        # ── Giả lập tính phí ──
        # Base fee: 15,000 VND
        # Per kg: 5,000 VND
        # Distance factor: random 1.0 - 3.0 (simulating distance)
        base_fee = 15000
        per_kg_fee = 5000
        distance_factor = round(random.uniform(1.0, 3.0), 1)

        total_weight = weight_kg * quantity
        shipping_fee = round(base_fee + (per_kg_fee * total_weight * distance_factor), 0)

        # Estimated delivery: 2-7 days
        estimated_days = random.randint(2, 7)

        return Response({
            'origin': origin,
            'destination': destination,
            'total_weight_kg': total_weight,
            'distance_factor': distance_factor,
            'shipping_fee': shipping_fee,
            'estimated_delivery_days': estimated_days,
            'estimated_delivery_date': (timezone.now().date() + timedelta(days=estimated_days)).isoformat(),
            'carrier': random.choice(['GHN Express', 'GHTK', 'Viettel Post', 'Ninja Van', 'J&T Express']),
        })


class WebhookSimulateView(APIView):
    """
    POST /api/shipping/webhook/simulate - Webhook giả lập
    Tự động chuyển shipment qua tất cả trạng thái:
        Processing → Picked_up → In_transit → Delivered
    Sau đó gọi ngược order-service cập nhật trạng thái đơn hàng.

    Đây là webhook giả lập cho mục đích demo/dev.
    Trong production, webhook này sẽ được thay bằng callback từ 3PL (GHN, GHTK, ...).
    """
    permission_classes = [IsStaffOrAdmin]

    def post(self, request):
        serializer = WebhookSimulateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order_id = serializer.validated_data['order_id']

        shipment = Shipment.objects.filter(order_id=order_id).first()
        if not shipment:
            return Response(
                {"detail": f"Không tìm thấy shipment cho order {order_id}"},
                status=status.HTTP_404_NOT_FOUND
            )

        # ── Giả lập chuyển trạng thái tự động ──
        transitions = []

        if shipment.status == 'Processing':
            shipment.status = 'Picked_up'
            shipment.shipped_at = timezone.now()
            shipment.save()
            transitions.append('Processing → Picked_up')

        if shipment.status == 'Picked_up':
            shipment.status = 'In_transit'
            shipment.save()
            transitions.append('Picked_up → In_transit')

        if shipment.status == 'In_transit':
            shipment.status = 'Delivered'
            shipment.delivered_at = timezone.now()
            shipment.save()
            transitions.append('In_transit → Delivered')

        # ── Gửi Kafka Event thay vì gọi HTTP đồng bộ ──
        if shipment.status == 'Delivered':
            success = send_event('shipment.delivered', {'order_id': order_id})
            if success:
                transitions.append(f'Bắn Kafka Event: shipment.delivered (Order #{order_id})')
            else:
                logger.warning(f"Thất bại khi gửi Kafka event cho đơn hàng {order_id}")

        return Response({
            'shipment': ShipmentSerializer(shipment).data,
            'webhook_result': 'SUCCESS',
            'transitions': transitions,
            'message': f'Webhook giả lập hoàn tất. Shipment #{shipment.id} đã được giao thành công.',
        })
