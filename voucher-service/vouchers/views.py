from django.utils import timezone
from django.db.models import F
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from .models import Voucher, VoucherUsage
from .serializers import (
    VoucherSerializer, VoucherCreateSerializer,
    VoucherApplySerializer, VoucherUseSerializer,
    VoucherUsageSerializer,
)
from .jwt_auth import IsAuthenticated, IsAdmin, IsStaffOrAdmin


class VoucherCreateView(APIView):
    """POST /api/vouchers/create — Tạo voucher mới (admin/vendor)"""
    permission_classes = [IsStaffOrAdmin]

    def post(self, request):
        serializer = VoucherCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if Voucher.objects.filter(code=data['code']).exists():
            return Response(
                {"detail": f"Mã voucher '{data['code']}' đã tồn tại"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Force vendor_id if user is a vendor
        if hasattr(request.user, 'role') and request.user.role == 'vendor':
            data['vendor_id'] = request.user.user_id
        elif 'vendor_id' in request.data:
            data['vendor_id'] = request.data['vendor_id']

        voucher = Voucher.objects.create(**data)
        return Response(VoucherSerializer(voucher).data, status=status.HTTP_201_CREATED)


class VoucherListView(APIView):
    """GET /api/vouchers/ — Danh sách vouchers (admin/vendor)"""
    permission_classes = [IsStaffOrAdmin]

    def get(self, request):
        vouchers = Voucher.objects.all()
        if hasattr(request.user, 'role') and request.user.role == 'vendor':
            vouchers = vouchers.filter(vendor_id=request.user.user_id)
        elif request.query_params.get('vendor_id'):
            vouchers = vouchers.filter(vendor_id=request.query_params.get('vendor_id'))
            
        is_active = request.query_params.get('is_active')
        if is_active is not None:
            vouchers = vouchers.filter(is_active=is_active.lower() == 'true')
        return Response(VoucherSerializer(vouchers, many=True).data)


class VoucherAvailableView(APIView):
    """GET /api/vouchers/available — Danh sách vouchers đang hoạt động (public)"""
    permission_classes = [AllowAny]

    def get(self, request):
        now = timezone.now()
        vouchers = Voucher.objects.filter(
            is_active=True,
            valid_from__lte=now,
            valid_to__gte=now,
            used_count__lt=F('usage_limit'),
        )
        return Response(VoucherSerializer(vouchers, many=True).data)


from rest_framework.exceptions import ValidationError

def validate_and_calculate_discount(voucher, user_id, order_total, items):
    """
    Hàm helper kiểm tra điều kiện áp dụng và tính toán discount cho từng voucher.
    """
    # 1. Kiểm tra thời hạn và tổng giới hạn lượt dùng
    if not voucher.is_valid:
        raise ValidationError(f"Voucher {voucher.code} đã hết hạn hoặc đã hết lượt sử dụng.")

    # 2. Kiểm tra giới hạn lượt dùng của user (Fixed vs Percentage)
    user_usage_count = VoucherUsage.objects.filter(
        voucher=voucher, user_id=user_id
    ).count()

    if voucher.discount_type == 'fixed':
        if user_usage_count >= 1:
            raise ValidationError(f"Bạn đã sử dụng voucher {voucher.code} rồi (loại cố định tối đa 1 lần).")
    # Nếu là percentage, không khống chế số lần user sử dụng (dùng thoải mái)

    # 3. Phân chia phạm vi áp dụng (Vendor vs Admin)
    if voucher.vendor_id is not None:
        # Voucher của Vendor: Chỉ áp dụng trên các sản phẩm của Vendor đó
        if items:
            vendor_items = [item for item in items if item.get('vendor_id') == voucher.vendor_id]
            vendor_subtotal = sum(item['price'] * item['quantity'] for item in vendor_items)
            
            if vendor_subtotal <= 0:
                raise ValidationError(f"Voucher {voucher.code} chỉ có hiệu lực cho sản phẩm của cửa hàng này.")
            
            if vendor_subtotal < voucher.min_order_amount:
                raise ValidationError(
                    f"Đơn hàng của cửa hàng này tối thiểu {voucher.min_order_amount} để áp dụng voucher {voucher.code}."
                )
            
            discount = voucher.calculate_discount(vendor_subtotal)
        else:
            # Fallback nếu không truyền items
            if order_total < voucher.min_order_amount:
                raise ValidationError(
                    f"Đơn hàng tối thiểu {voucher.min_order_amount} để áp dụng voucher {voucher.code}."
                )
            discount = voucher.calculate_discount(order_total)
    else:
        # Voucher của Admin: Áp dụng trên toàn bộ giỏ hàng
        if order_total < voucher.min_order_amount:
            raise ValidationError(
                f"Đơn hàng tối thiểu {voucher.min_order_amount} để áp dụng voucher {voucher.code}."
            )
        discount = voucher.calculate_discount(order_total)

    return discount


class VoucherApplyView(APIView):
    """
    POST /api/vouchers/apply — Validate voucher + tính discount (hỗ trợ items)
    Body: { "code": "SAVE10", "order_total": 500000, "items": [...] }
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = VoucherApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        code = serializer.validated_data['code']
        order_total = serializer.validated_data['order_total']
        items = serializer.validated_data.get('items', [])
        user_id = request.user.user_id

        try:
            voucher = Voucher.objects.get(code=code)
        except Voucher.DoesNotExist:
            return Response(
                {"detail": f"Mã voucher '{code}' không tồn tại"},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            discount = validate_and_calculate_discount(voucher, user_id, order_total, items)
        except ValidationError as e:
            return Response({"detail": e.detail[0] if isinstance(e.detail, list) else str(e.detail)}, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            "valid": True,
            "voucher": VoucherSerializer(voucher).data,
            "order_total": order_total,
            "discount_amount": round(discount, 2),
            "final_price": round(order_total - discount, 2),
        })


class VoucherApplyMultipleView(APIView):
    """
    POST /api/vouchers/apply-multiple — Validate nhiều voucher cùng lúc
    Body: { "codes": ["SAVE10", "VEND1"], "order_total": 500000, "items": [...] }
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from .serializers import VoucherApplyMultipleSerializer
        serializer = VoucherApplyMultipleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        codes = serializer.validated_data['codes']
        order_total = serializer.validated_data['order_total']
        items = serializer.validated_data.get('items', [])
        user_id = request.user.user_id

        if not codes:
            return Response({
                "valid": True,
                "vouchers": [],
                "total_discount": 0.0,
                "final_price": order_total
            })

        # Loại bỏ các mã bị trùng trong request
        unique_codes = list(set(codes))
        vouchers = []
        for code in unique_codes:
            try:
                voucher = Voucher.objects.get(code=code)
                vouchers.append(voucher)
            except Voucher.DoesNotExist:
                return Response(
                    {"detail": f"Mã voucher '{code}' không tồn tại."},
                    status=status.HTTP_404_NOT_FOUND
                )

        # Phân loại Admin vs Vendor vouchers
        admin_vouchers = [v for v in vouchers if v.vendor_id is None]
        vendor_vouchers = [v for v in vouchers if v.vendor_id is not None]

        # Kiểm tra giới hạn: Tối đa 1 voucher Admin
        if len(admin_vouchers) > 1:
            return Response(
                {"detail": "Chỉ được áp dụng tối đa 1 voucher của Admin cho mỗi đơn hàng."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Kiểm tra giới hạn: Tối đa 1 voucher cho mỗi vendor/cửa hàng
        vendor_ids = [v.vendor_id for v in vendor_vouchers]
        if len(vendor_ids) != len(set(vendor_ids)):
            return Response(
                {"detail": "Chỉ được áp dụng tối đa 1 voucher của mỗi cửa hàng cho mỗi đơn hàng."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate từng voucher và cộng dồn discount
        applied_vouchers_data = []
        total_discount = 0.0

        for voucher in vouchers:
            try:
                discount = validate_and_calculate_discount(voucher, user_id, order_total, items)
                total_discount += discount
                applied_vouchers_data.append({
                    "id": voucher.id,
                    "code": voucher.code,
                    "discount_type": voucher.discount_type,
                    "discount_value": voucher.discount_value,
                    "vendor_id": voucher.vendor_id,
                    "discount_amount": round(discount, 2)
                })
            except ValidationError as e:
                err_msg = e.detail[0] if isinstance(e.detail, list) else str(e.detail)
                return Response({"detail": err_msg}, status=status.HTTP_400_BAD_REQUEST)

        # Tổng số tiền giảm không vượt quá tổng giá trị đơn hàng
        total_discount = min(total_discount, order_total)

        return Response({
            "valid": True,
            "vouchers": applied_vouchers_data,
            "total_discount": round(total_discount, 2),
            "final_price": round(order_total - total_discount, 2)
        })



class VoucherUseView(APIView):
    """
    POST /api/vouchers/use — Đánh dấu đã sử dụng (gọi bởi order-service)
    Body: { "code": "SAVE10", "user_id": 1, "order_id": 123 }
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = VoucherUseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        code = serializer.validated_data['code']
        user_id = serializer.validated_data['user_id']
        order_id = serializer.validated_data['order_id']

        try:
            voucher = Voucher.objects.get(code=code)
        except Voucher.DoesNotExist:
            return Response({"detail": "Voucher not found"}, status=status.HTTP_404_NOT_FOUND)

        if not voucher.is_valid:
            return Response({"detail": "Voucher không còn hiệu lực"}, status=status.HTTP_400_BAD_REQUEST)

        # Create usage record + increment counter
        VoucherUsage.objects.create(
            voucher=voucher, user_id=user_id, order_id=order_id
        )
        voucher.used_count = F('used_count') + 1
        voucher.save(update_fields=['used_count', 'updated_at'])

        return Response({"detail": f"Voucher '{code}' đã được sử dụng cho order #{order_id}"})


class VoucherReleaseView(APIView):
    """
    POST /api/vouchers/release — Hoàn trả voucher khi hủy đơn (gọi bởi order-service)
    Body: { "code": "SAVE10", "user_id": 1, "order_id": 123 }
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        code = request.data.get('code')
        order_id = request.data.get('order_id')

        try:
            voucher = Voucher.objects.get(code=code)
        except Voucher.DoesNotExist:
            return Response({"detail": "Voucher not found"}, status=status.HTTP_404_NOT_FOUND)

        usage = VoucherUsage.objects.filter(
            voucher=voucher, order_id=order_id
        ).first()
        if usage:
            usage.delete()
            voucher.used_count = max(0, voucher.used_count - 1)
            voucher.save(update_fields=['used_count', 'updated_at'])
            return Response({"detail": f"Voucher '{code}' đã được hoàn trả"})

        return Response({"detail": "Không tìm thấy lịch sử sử dụng"}, status=status.HTTP_404_NOT_FOUND)


class VoucherDetailView(APIView):
    """GET/PUT/DELETE /api/vouchers/<id>/ — CRUD (admin/vendor)"""
    permission_classes = [IsStaffOrAdmin]

    def get(self, request, pk):
        try:
            voucher = Voucher.objects.get(pk=pk)
        except Voucher.DoesNotExist:
            return Response({"detail": "Voucher not found"}, status=status.HTTP_404_NOT_FOUND)
        
        # Check ownership
        if hasattr(request.user, 'role') and request.user.role == 'vendor' and voucher.vendor_id != request.user.user_id:
            return Response({"detail": "Không có quyền xem voucher này"}, status=status.HTTP_403_FORBIDDEN)
            
        return Response(VoucherSerializer(voucher).data)

    def put(self, request, pk):
        try:
            voucher = Voucher.objects.get(pk=pk)
        except Voucher.DoesNotExist:
            return Response({"detail": "Voucher not found"}, status=status.HTTP_404_NOT_FOUND)

        # Check ownership
        if hasattr(request.user, 'role') and request.user.role == 'vendor' and voucher.vendor_id != request.user.user_id:
            return Response({"detail": "Không có quyền chỉnh sửa voucher này"}, status=status.HTTP_403_FORBIDDEN)

        for field in ['code', 'description', 'discount_type', 'discount_value',
                       'min_order_amount', 'max_discount', 'usage_limit',
                       'max_per_user', 'valid_from', 'valid_to', 'is_active', 'vendor_id']:
            if field in request.data:
                setattr(voucher, field, request.data[field])
        voucher.save()
        return Response(VoucherSerializer(voucher).data)

    def delete(self, request, pk):
        try:
            voucher = Voucher.objects.get(pk=pk)
        except Voucher.DoesNotExist:
            return Response({"detail": "Voucher not found"}, status=status.HTTP_404_NOT_FOUND)

        # Check ownership
        if hasattr(request.user, 'role') and request.user.role == 'vendor' and voucher.vendor_id != request.user.user_id:
            return Response({"detail": "Không có quyền xóa voucher này"}, status=status.HTTP_403_FORBIDDEN)

        voucher.is_active = False
        voucher.save()
        return Response({"detail": "Voucher đã bị vô hiệu hóa"})


class VoucherUsageHistoryView(APIView):
    """GET /api/vouchers/history — Lịch sử sử dụng voucher (admin)"""
    permission_classes = [IsAdmin]

    def get(self, request):
        usages = VoucherUsage.objects.select_related('voucher').all()

        voucher_code = request.query_params.get('code')
        if voucher_code:
            usages = usages.filter(voucher__code=voucher_code)

        user_id = request.query_params.get('user_id')
        if user_id:
            usages = usages.filter(user_id=user_id)

        return Response(VoucherUsageSerializer(usages, many=True).data)
