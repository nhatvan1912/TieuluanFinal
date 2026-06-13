from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemCreateSerializer
from .jwt_auth import IsAuthenticated, IsOwnerOrAdmin


class CartAddView(APIView):
    """POST /api/cart/add - Thêm sản phẩm vào giỏ (Chương 2 - 2.5.3)"""
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def post(self, request):
        serializer = CartItemCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_id = serializer.validated_data['user_id']
        product_id = serializer.validated_data['product_id']
        vendor_id = serializer.validated_data.get('vendor_id')
        quantity = serializer.validated_data['quantity']
        price = serializer.validated_data.get('price', 0.0)

        # Get or create cart
        cart, _ = Cart.objects.get_or_create(user_id=user_id)

        # Check if item already exists
        item, created = CartItem.objects.get_or_create(
            cart=cart, product_id=product_id,
            defaults={'quantity': quantity, 'vendor_id': vendor_id, 'price': price}
        )
        if not created:
            item.quantity += quantity
            item.price = price
            if vendor_id and not item.vendor_id:
                item.vendor_id = vendor_id
            item.save()

        return Response(CartSerializer(cart).data, status=status.HTTP_200_OK)



class CartView(APIView):
    """GET /api/cart/ - Xem giỏ hàng (Chương 2 - 2.5.3)"""
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def get(self, request):
        user_id = request.query_params.get('user_id')
        if not user_id:
            return Response({"detail": "Cần truyền user_id"}, status=status.HTTP_400_BAD_REQUEST)
        cart = Cart.objects.filter(user_id=user_id).first()
        if not cart:
            return Response({"detail": "Giỏ hàng trống"}, status=status.HTTP_404_NOT_FOUND)
        return Response(CartSerializer(cart).data)


class CartRemoveView(APIView):
    """DELETE /api/cart/remove - Xóa sản phẩm khỏi giỏ (Chương 2 - 2.5.3)"""
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def delete(self, request):
        user_id = request.data.get('user_id')
        product_id = request.data.get('product_id')

        cart = Cart.objects.filter(user_id=user_id).first()
        if not cart:
            return Response({"detail": "Giỏ hàng không tồn tại"}, status=status.HTTP_404_NOT_FOUND)

        item = CartItem.objects.filter(cart=cart, product_id=product_id).first()
        if not item:
            return Response({"detail": "Sản phẩm không có trong giỏ"}, status=status.HTTP_404_NOT_FOUND)

        item.delete()
        return Response(CartSerializer(cart).data)


class CartClearView(APIView):
    """DELETE /api/cart/clear - Xóa toàn bộ giỏ hàng sau khi đặt hàng"""
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def delete(self, request):
        user_id = request.query_params.get('user_id') or request.data.get('user_id')
        if not user_id:
            return Response({"detail": "Cần truyền user_id"}, status=status.HTTP_400_BAD_REQUEST)

        cart = Cart.objects.filter(user_id=user_id).first()
        if cart:
            cart.items.all().delete()
            return Response({"detail": "Đã xóa toàn bộ giỏ hàng"})
        return Response({"detail": "Giỏ hàng không tồn tại"}, status=status.HTTP_404_NOT_FOUND)


class CartUpdateView(APIView):
    """PUT /api/cart/update - Cập nhật số lượng sản phẩm trong giỏ"""
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def put(self, request):
        user_id = request.data.get('user_id')
        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity', 1)

        cart = Cart.objects.filter(user_id=user_id).first()
        if not cart:
            return Response({"detail": "Giỏ hàng không tồn tại"}, status=status.HTTP_404_NOT_FOUND)

        item = CartItem.objects.filter(cart=cart, product_id=product_id).first()
        if not item:
            return Response({"detail": "Sản phẩm không có trong giỏ"}, status=status.HTTP_404_NOT_FOUND)

        if quantity <= 0:
            item.delete()
        else:
            item.quantity = quantity
            item.save()
        return Response(CartSerializer(cart).data)
