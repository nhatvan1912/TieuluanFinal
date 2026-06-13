from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
import uuid
from .models import Payment, Wallet, WalletTransaction
from .serializers import (
    PaymentSerializer, PaymentCreateSerializer, RefundSerializer,
    WalletSerializer, WalletTransactionSerializer, OrderSettlementSerializer
)
from .jwt_auth import IsAuthenticated, IsAdmin



class PaymentPayView(APIView):
    """POST /api/payment/pay - Xử lý thanh toán (Chương 2 - 2.7.3)"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order_id = serializer.validated_data['order_id']
        amount = serializer.validated_data['amount']
        payment_method = serializer.validated_data.get('payment_method', 'COD')

        # Kiểm tra đã thanh toán chưa
        existing = Payment.objects.filter(order_id=order_id, status='Success').first()
        if existing:
            return Response(
                {"detail": f"Order {order_id} đã được thanh toán"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Tạo transaction_id giả lập
        transaction_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"

        # Tạo payment — luôn Success (theo yêu cầu)
        payment = Payment.objects.create(
            order_id=order_id,
            amount=amount,
            payment_method=payment_method,
            transaction_id=transaction_id,
            status='Success',
        )
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class PaymentStatusView(APIView):
    """GET /api/payment/status - Kiểm tra trạng thái (Chương 2 - 2.7.3)"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        order_id = request.query_params.get('order_id')
        if not order_id:
            return Response({"detail": "Cần truyền order_id"}, status=status.HTTP_400_BAD_REQUEST)
        payment = Payment.objects.filter(order_id=order_id).last()
        if not payment:
            return Response(
                {"detail": f"Không tìm thấy thanh toán cho order {order_id}"},
                status=status.HTTP_404_NOT_FOUND
            )
        return Response(PaymentSerializer(payment).data)


class PaymentRefundView(APIView):
    """POST /api/payment/refund - Hoàn tiền khi hủy đơn"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = RefundSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order_id = serializer.validated_data['order_id']

        payment = Payment.objects.filter(order_id=order_id, status='Success').first()
        if not payment:
            return Response(
                {"detail": f"Không tìm thấy thanh toán thành công cho order {order_id}"},
                status=status.HTTP_404_NOT_FOUND
            )

        payment.status = 'Refunded'
        payment.save()

        return Response({
            "detail": f"Đã hoàn tiền {payment.amount} cho order {order_id}",
            "payment": PaymentSerializer(payment).data,
        })


class PaymentListView(APIView):
    """GET /api/payment/ - Danh sách payments (Admin only)"""
    permission_classes = [IsAdmin]

    def get(self, request):
        payments = Payment.objects.all().order_by('-created_at')

        # Filter by status
        pay_status = request.query_params.get('status')
        if pay_status:
            payments = payments.filter(status=pay_status)

        # Filter by order_id
        order_id = request.query_params.get('order_id')
        if order_id:
            payments = payments.filter(order_id=order_id)

        return Response(PaymentSerializer(payments, many=True).data)


class WalletBalanceView(APIView):
    """GET /api/payment/wallet - Lấy số dư ví của user hiện tại"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_id = request.user.user_id
        wallet, _ = Wallet.objects.get_or_create(user_id=user_id)
        return Response(WalletSerializer(wallet).data)


class WalletTransactionListView(APIView):
    """GET /api/payment/wallet/transactions - Lịch sử giao dịch ví"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_id = request.user.user_id
        wallet, _ = Wallet.objects.get_or_create(user_id=user_id)
        transactions = wallet.transactions.all().order_by('-created_at')
        return Response(WalletTransactionSerializer(transactions, many=True).data)


class OrderSettlementView(APIView):
    """
    POST /api/payment/settle - Đối soát đơn hàng khi giao thành công.
    Được gọi từ order-service nội bộ.
    """
    permission_classes = [IsAuthenticated] # Internal call via ServiceJWTAuthentication

    def post(self, request):
        serializer = OrderSettlementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order_id = serializer.validated_data['order_id']
        vendor_id = serializer.validated_data.get('vendor_id')
        final_price = serializer.validated_data['final_price']

        # 1. Kiểm tra đã đối soát chưa
        reference_id = f"ORDER-{order_id}"

        with transaction.atomic():
            if WalletTransaction.objects.filter(reference_id=reference_id).exists():
                return Response(
                    {"detail": f"Order {order_id} đã được đối soát trước đó."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # 2. Tính toán: Sàn 5%, Seller 95%
            platform_fee = round(final_price * 0.05, 2)
            seller_earnings = round(final_price - platform_fee, 2)

            transactions = []

            # 3. Cộng tiền cho Admin (Platform)
            admin_wallet, _ = Wallet.objects.get_or_create(user_id=1)
            admin_wallet = Wallet.objects.select_for_update().get(id=admin_wallet.id)
            admin_wallet.balance += platform_fee
            admin_wallet.save()

            transactions.append(WalletTransaction(
                wallet=admin_wallet,
                amount=platform_fee,
                transaction_type='CREDIT',
                reference_id=reference_id,
                description=f"Phí hoa hồng (5%) từ đơn hàng #{order_id}"
            ))

            # 4. Cộng tiền cho Vendor (nếu có vendor)
            if vendor_id and vendor_id != 0:
                vendor_wallet, _ = Wallet.objects.get_or_create(user_id=vendor_id)
                vendor_wallet = Wallet.objects.select_for_update().get(id=vendor_wallet.id)
                vendor_wallet.balance += seller_earnings
                vendor_wallet.save()

                transactions.append(WalletTransaction(
                    wallet=vendor_wallet,
                    amount=seller_earnings,
                    transaction_type='CREDIT',
                    reference_id=reference_id,
                    description=f"Doanh thu từ đơn hàng #{order_id} (đã trừ 5% phí sàn)"
                ))
            else:
                # Nếu không có vendor (hàng của sàn), toàn bộ tiền vào Admin
                admin_wallet.balance += seller_earnings
                admin_wallet.save()
                transactions.append(WalletTransaction(
                    wallet=admin_wallet,
                    amount=seller_earnings,
                    transaction_type='CREDIT',
                    reference_id=reference_id,
                    description=f"Doanh thu trực tiếp từ đơn hàng #{order_id} (hàng của sàn)"
                ))

            WalletTransaction.objects.bulk_create(transactions)

        return Response({
            "detail": "Đối soát thành công",
            "order_id": order_id,
            "platform_fee": platform_fee,
            "seller_earnings": seller_earnings if vendor_id else 0,
        }, status=status.HTTP_200_OK)
