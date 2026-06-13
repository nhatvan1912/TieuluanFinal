import os
import logging
from collections import defaultdict

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from .models import Order, OrderItem
from .serializers import OrderSerializer, OrderCreateSerializer
from .jwt_auth import IsAuthenticated, IsStaffOrAdmin, IsAdmin
from .kafka_producer import send_event
from .saga import compensate_stock, compensate_voucher, compensate_order
from .utils import (
    _call_service, PRODUCT_SERVICE_URL, PAYMENT_SERVICE_URL,
    SHIPPING_SERVICE_URL, CART_SERVICE_URL, VOUCHER_SERVICE_URL
)

logger = logging.getLogger(__name__)


class OrderCreateView(APIView):
    """
    POST /api/orders/create - Tạo đơn hàng hoàn chỉnh (Multi-Vendor)
    Flow:
      1. Verify stock từng item → product-service
      2. Deduct stock → product-service
      3. Tạo Parent Order + Sub Orders (nhóm theo vendor_id)
      4. Gọi payment-service (luôn success)
      5. Gọi shipping-service tạo shipment cho mỗi sub order
      6. Gọi webhook giả lập tự động xác nhận ship
      7. Clear cart → cart-service
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_id = serializer.validated_data['user_id']
        items_data = serializer.validated_data['items']
        shipping_address = serializer.validated_data.get('shipping_address', '')
        payment_method = serializer.validated_data.get('payment_method', 'COD')
        note = serializer.validated_data.get('note', '')

        total_price = sum(item['price'] * item['quantity'] for item in items_data)

        # ── Bước 1 & 2: Deduct stock (Bulk API) ──
        # Sử dụng API mới của Product Service để trừ tồn kho hàng loạt trong 1 request
        bulk_items = [{'product_id': item['product_id'], 'quantity': item['quantity']} for item in items_data]
        resp = _call_service(
            'POST',
            f"{PRODUCT_SERVICE_URL}/api/products/bulk-deduct-stock",
            json={'items': bulk_items}
        )
        
        if not resp or resp.status_code != 200:
            error_msg = "Không đủ tồn kho cho một số sản phẩm."
            if resp and resp.status_code == 400:
                error_msg = resp.json().get('detail', error_msg)
            return Response({
                "detail": error_msg,
                "error_code": "STOCK_DEDUCTION_FAILED",
            }, status=status.HTTP_400_BAD_REQUEST)

        # ── Bước 3: Apply voucher nếu có ──
        voucher_codes = request.data.get('voucher_codes', [])
        if not voucher_codes and request.data.get('voucher_code'):
            voucher_codes = [request.data.get('voucher_code')]
        
        voucher_codes = [code for code in voucher_codes if code]
        discount_amount = 0

        if voucher_codes:
            val_items = [{
                'product_id': item['product_id'],
                'vendor_id': item.get('vendor_id') or None,
                'price': float(item['price']),
                'quantity': int(item['quantity'])
            } for item in items_data]

            resp = _call_service(
                'POST',
                f"{VOUCHER_SERVICE_URL}/api/vouchers/apply-multiple",
                json={
                    'codes': voucher_codes,
                    'order_total': float(total_price),
                    'items': val_items
                }
            )
            if resp and resp.status_code == 200:
                voucher_data = resp.json()
                discount_amount = voucher_data.get('total_discount', 0)
            else:
                # SAGA COMPENSATION: Áp dụng voucher thất bại -> Hoàn lại tồn kho
                compensate_stock(items_data)
                err_detail = "Voucher không hợp lệ hoặc đã hết hạn."
                if resp and resp.status_code == 400:
                    err_detail = resp.json().get('detail', err_detail)
                return Response({
                    "detail": err_detail,
                    "error_code": "VOUCHER_FAILED",
                }, status=status.HTTP_400_BAD_REQUEST)

        final_price = total_price - discount_amount

        # ── Bước 4: Nhóm items theo vendor_id ──
        vendor_groups = defaultdict(list)
        for item_data in items_data:
            vid = item_data.get('vendor_id') or 0  # 0 = no vendor (platform-owned)
            vendor_groups[vid].append(item_data)

        has_multiple_vendors = len(vendor_groups) > 1

        try:
            with transaction.atomic():
                if has_multiple_vendors:
                    # ── Tạo Parent Order ──
                    parent_order = Order.objects.create(
                        user_id=user_id,
                        total_price=total_price,
                        discount_amount=discount_amount,
                        final_price=final_price,
                        status='PENDING',
                        shipping_address=shipping_address,
                        payment_method=payment_method,
                        note=note,
                        is_parent=True,
                    )

                    # ── Tạo Sub Orders cho mỗi vendor ──
                    sub_orders = []
                    for vid, vendor_items in vendor_groups.items():
                        sub_total = sum(it['price'] * it['quantity'] for it in vendor_items)
                        sub_order = Order.objects.create(
                            user_id=user_id,
                            total_price=sub_total,
                            final_price=sub_total,
                            status='PENDING',
                            shipping_address=shipping_address,
                            payment_method=payment_method,
                            parent_order=parent_order,
                            vendor_id=vid if vid != 0 else None,
                        )
                        for item_data in vendor_items:
                            OrderItem.objects.create(
                                order=sub_order,
                                product_id=item_data['product_id'],
                                product_name=item_data.get('product_name', ''),
                                product_image=item_data.get('product_image', ''),
                                quantity=item_data['quantity'],
                                price=item_data['price'],
                            )
                        sub_orders.append(sub_order)

                    order = parent_order  # reference for payment/response
                else:
                    # ── Single vendor: tạo 1 order duy nhất ──
                    vid = list(vendor_groups.keys())[0]
                    order = Order.objects.create(
                        user_id=user_id,
                        total_price=total_price,
                        discount_amount=discount_amount,
                        final_price=final_price,
                        status='PENDING',
                        shipping_address=shipping_address,
                        payment_method=payment_method,
                        note=note,
                        vendor_id=vid if vid != 0 else None,
                    )
                    for item_data in items_data:
                        OrderItem.objects.create(
                            order=order,
                            product_id=item_data['product_id'],
                            product_name=item_data.get('product_name', ''),
                            product_image=item_data.get('product_image', ''),
                            quantity=item_data['quantity'],
                            price=item_data['price'],
                        )
                    sub_orders = []

                # ── Bước 5: Gọi Payment Service ──
                resp = _call_service(
                    'POST',
                    f"{PAYMENT_SERVICE_URL}/api/payment/pay",
                    json={
                        'order_id': order.id,
                        'amount': final_price,
                        'payment_method': payment_method,
                    }
                )
                
                if resp and resp.status_code in [200, 201]:
                    order.status = 'PAID_AND_PROCESSING'
                    order.save()
                    for sub in sub_orders:
                        sub.status = 'PAID_AND_PROCESSING'
                        sub.save()

                    # ── Ghi Event vào Outbox CÙNG TRANSACTION ──
                    
                    # 1. Event gửi email
                    send_event('order.created', {
                        'order_id': order.id,
                        'user_id': user_id,
                        'email': request.data.get('email', ''),
                        'total_price': total_price,
                        'final_price': final_price,
                        'payment_method': payment_method,
                        'status': order.status,
                        'is_parent': order.is_parent,
                        'sub_order_ids': [s.id for s in sub_orders],
                    })

                    # 2. Event trigger Shipping Service (thay cho HTTP calls cũ)
                    sub_orders_data = [{'order_id': s.id, 'vendor_id': s.vendor_id} for s in sub_orders]
                    send_event('order.paid', {
                        'order_id': order.id,
                        'user_id': user_id,
                        'shipping_address': shipping_address,
                        'vendor_id': order.vendor_id,
                        'sub_orders': sub_orders_data
                    })
                else:
                    # SAGA COMPENSATION: Thanh toán thất bại
                    compensate_order(order, sub_orders, status='PAYMENT_FAILED')
                    compensate_stock(items_data)
                    compensate_voucher(voucher_codes, order.id)
                    
                    # Log event thất bại
                    send_event('order.payment_failed', {
                        'order_id': order.id,
                        'user_id': user_id,
                        'error': 'Thanh toán thất bại, đã rollback toàn bộ'
                    })
                    
                    return Response({
                        "detail": "Thanh toán thất bại. Đơn hàng đã bị hủy và hoàn trả tồn kho.",
                        "error_code": "PAYMENT_FAILED",
                    }, status=status.HTTP_402_PAYMENT_REQUIRED)

        except Exception as e:
            logger.error(f"Error creating order: {e}")
            # Lỗi DB nội bộ -> Compensation external services
            compensate_stock(items_data)
            compensate_voucher(voucher_codes, None)
            return Response({"detail": "Lỗi hệ thống khi tạo đơn hàng."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # ── Bước 6: Clear cart (Non-critical) ──
        _call_service('DELETE', f"{CART_SERVICE_URL}/api/cart/clear?user_id={user_id}")

        # ── Bước 7: Mark voucher as used (Non-critical) ──
        if voucher_codes and order.status != 'PAYMENT_FAILED':
            for code in voucher_codes:
                if code:
                    _call_service(
                        'POST',
                        f"{VOUCHER_SERVICE_URL}/api/vouchers/use",
                        json={'code': code, 'user_id': user_id, 'order_id': order.id}
                    )

        order.refresh_from_db()
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderCancelView(APIView):
    """
    POST /api/orders/<id>/cancel - Hủy đơn hàng
    Chỉ hủy được khi status = PENDING hoặc CONFIRMED
    Flow:
      1. Kiểm tra status
      2. Restore stock → product-service
      3. Refund → payment-service (nếu đã thanh toán)
      4. Cập nhật status = CANCELLED
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({"detail": "Order not found"}, status=status.HTTP_404_NOT_FOUND)

        # Chỉ owner hoặc admin/staff mới được hủy
        if (hasattr(request.user, 'role') and request.user.role == 'customer'
                and order.user_id != request.user.user_id):
            return Response({"detail": "Không có quyền hủy đơn này"}, status=status.HTTP_403_FORBIDDEN)

        # Chỉ hủy khi PENDING, CONFIRMED, hoặc PAID_AND_PROCESSING
        cancelable = ['PENDING', 'CONFIRMED', 'PAID_AND_PROCESSING']
        if order.status not in cancelable:
            return Response({
                "detail": f"Không thể hủy đơn ở trạng thái {order.status}. Chỉ hủy khi: {', '.join(cancelable)}",
            }, status=status.HTTP_400_BAD_REQUEST)

        # ── Restore stock (from items or sub-order items) ──
        if order.is_parent:
            for sub in order.sub_orders.all():
                for item in sub.items.all():
                    _call_service(
                        'POST',
                        f"{PRODUCT_SERVICE_URL}/api/products/{item.product_id}/restore-stock",
                        json={'quantity': item.quantity}
                    )
                sub.status = 'CANCELLED'
                sub.save()
        else:
            for item in order.items.all():
                _call_service(
                    'POST',
                    f"{PRODUCT_SERVICE_URL}/api/products/{item.product_id}/restore-stock",
                    json={'quantity': item.quantity}
                )

        # ── Refund nếu đã thanh toán ──
        if order.status == 'PAID_AND_PROCESSING':
            _call_service(
                'POST',
                f"{PAYMENT_SERVICE_URL}/api/payment/refund",
                json={'order_id': order.id}
            )

        order.status = 'CANCELLED'
        order.save()

        # ── Release voucher ──
        if order.discount_amount > 0:
            voucher_codes = request.data.get('voucher_codes', [])
            if not voucher_codes and request.data.get('voucher_code'):
                voucher_codes = [request.data.get('voucher_code')]
            for code in voucher_codes:
                if code:
                    _call_service(
                        'POST',
                        f"{VOUCHER_SERVICE_URL}/api/vouchers/release",
                        json={'code': code, 'order_id': order.id}
                    )

        # ── Kafka event ──
        send_event('order.cancelled', {
            'order_id': order.id,
            'user_id': order.user_id,
            'email': request.data.get('email', ''),
        })

        return Response(OrderSerializer(order).data)


class OrderListView(APIView):
    """GET /api/orders/ - Danh sách đơn hàng"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = Order.objects.all().order_by('-created_at')

        # Customers chỉ thấy đơn của mình
        if hasattr(request.user, 'role') and request.user.role == 'customer':
            orders = orders.filter(user_id=request.user.user_id)
        elif hasattr(request.user, 'role') and request.user.role == 'vendor':
            # Vendors only see their sub-orders
            orders = orders.filter(vendor_id=request.user.user_id)
        else:
            user_id = request.query_params.get('user_id')
            if user_id:
                orders = orders.filter(user_id=user_id)

        # Filter by status
        order_status = request.query_params.get('status')
        if order_status:
            orders = orders.filter(status=order_status)

        # Filter: only parent/standalone orders for customers (hide sub-orders)
        show_subs = request.query_params.get('show_subs', 'false')
        if show_subs.lower() != 'true':
            orders = orders.filter(parent_order__isnull=True)

        return Response(OrderSerializer(orders, many=True).data)


class OrderDetailView(APIView):
    """GET /api/orders/<id>/ - Chi tiết đơn hàng"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({"detail": "Order not found"}, status=status.HTTP_404_NOT_FOUND)

        if (hasattr(request.user, 'role')
                and request.user.role == 'customer'
                and order.user_id != request.user.user_id):
            return Response({"detail": "Không có quyền xem đơn này"}, status=status.HTTP_403_FORBIDDEN)

        return Response(OrderSerializer(order).data)


class OrderStatusUpdateView(APIView):
    """PUT /api/orders/<id>/status - Admin/Staff cập nhật trạng thái"""
    permission_classes = [IsStaffOrAdmin]

    def put(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({"detail": "Order not found"}, status=status.HTTP_404_NOT_FOUND)

        new_status = request.data.get('status')
        if not new_status:
            return Response({"detail": "Cần truyền status"}, status=status.HTTP_400_BAD_REQUEST)

        old_status = order.status
        order.status = new_status
        order.save()

        # Sync sub-orders status if this is a parent order
        if order.is_parent:
            order.sub_orders.all().update(status=new_status)

        # Trigger shipping nếu chuyển sang PAID_AND_PROCESSING
        if old_status != 'PAID_AND_PROCESSING' and new_status == 'PAID_AND_PROCESSING':
            # Thay vì gọi HTTP, gửi event để shipping-service xử lý qua Kafka
            sub_orders_data = []
            if order.is_parent:
                sub_orders_data = [{'order_id': s.id, 'vendor_id': s.vendor_id} for s in order.sub_orders.all()]
            
            send_event('order.paid', {
                'order_id': order.id,
                'user_id': order.user_id,
                'shipping_address': order.shipping_address or 'Chưa cung cấp',
                'vendor_id': order.vendor_id,
                'sub_orders': sub_orders_data
            })

        # Trigger settlement nếu giao hàng thành công (DELIVERED/COMPLETED)
        if old_status not in ['DELIVERED', 'COMPLETED'] and new_status in ['DELIVERED', 'COMPLETED']:
            # Đối soát cho các sub-orders nếu đây là parent, hoặc chính nó nếu là standalone/sub-order
            orders_to_settle = order.sub_orders.all() if order.is_parent else [order]
            for o in orders_to_settle:
                _call_service(
                    'POST',
                    f"{PAYMENT_SERVICE_URL}/api/payment/settle",
                    json={
                        'order_id': o.id,
                        'vendor_id': o.vendor_id,
                        'final_price': o.final_price,
                    }
                )

        return Response(OrderSerializer(order).data)


class OrderStatsView(APIView):
    """GET /api/orders/stats - Thống kê đơn hàng (Admin/Vendor/Staff)"""
    permission_classes = [IsStaffOrAdmin]

    def get(self, request):
        from django.db.models import Sum
        
        # If user is a vendor, they only see stats for their own sub-orders/standalone orders
        if hasattr(request.user, 'role') and request.user.role == 'vendor':
            orders = Order.objects.filter(vendor_id=request.user.user_id)
            total_orders = orders.count()
            total_revenue = orders.exclude(
                status__in=['CANCELLED', 'PAYMENT_FAILED']
            ).aggregate(total=Sum('final_price'))['total'] or 0

            stats_by_status = {}
            for code, label in Order.STATUS_CHOICES:
                stats_by_status[code] = orders.filter(status=code).count()
        else:
            # Admin or global staff sees everything
            main_orders = Order.objects.filter(parent_order__isnull=True)
            total_orders = main_orders.count()
            total_revenue = main_orders.exclude(
                status__in=['CANCELLED', 'PAYMENT_FAILED']
            ).aggregate(total=Sum('final_price'))['total'] or 0

            stats_by_status = {}
            for code, label in Order.STATUS_CHOICES:
                stats_by_status[code] = main_orders.filter(status=code).count()

        return Response({
            'total_orders': total_orders,
            'total_revenue': round(total_revenue, 2),
            **stats_by_status,
        })
