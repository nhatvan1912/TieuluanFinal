from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from django.db.models import Q, F
from .models import Product, Category, Book, Electronics, Fashion
from .serializers import (
    ProductSerializer, ProductCreateSerializer,
    CategorySerializer, StockActionSerializer,
)
from .jwt_auth import IsStaffOrAdmin, IsAuthenticated


class CategoryListView(APIView):
    """GET /api/products/categories - Danh sách categories"""
    permission_classes = [AllowAny]

    def get(self, request):
        categories = Category.objects.all()
        return Response(CategorySerializer(categories, many=True).data)

    def post(self, request):
        """POST /api/products/categories - Tạo category mới (admin/staff)"""
        self.permission_classes = [IsStaffOrAdmin]
        self.check_permissions(request)

        name = request.data.get('name')
        if not name:
            return Response({"detail": "Cần truyền name"}, status=status.HTTP_400_BAD_REQUEST)
        if Category.objects.filter(name=name).exists():
            return Response({"detail": "Category đã tồn tại"}, status=status.HTTP_400_BAD_REQUEST)
        cat = Category.objects.create(name=name)
        return Response(CategorySerializer(cat).data, status=status.HTTP_201_CREATED)


class ProductListView(APIView):
    """
    GET /api/products/ - Danh sách sản phẩm (public)
        ?search=laptop       - Tìm theo tên/mô tả
        ?category_id=1       - Lọc theo category
        ?min_price=100       - Giá tối thiểu
        ?max_price=1000      - Giá tối đa
        ?ordering=-price     - Sắp xếp (price, -price, name, -name, created_at)
        ?page=1&page_size=20 - Phân trang
    POST /api/products/ - Tạo sản phẩm mới (staff/admin only)
    """

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsStaffOrAdmin()]
        return [AllowAny()]

    def get(self, request):
        products = Product.objects.select_related(
            'category', 'book', 'electronics', 'fashion'
        ).filter(is_active=True)

        # ── Search ──
        search = request.query_params.get('search')
        if search:
            products = products.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )

        # ── Filter by category ──
        category_id = request.query_params.get('category_id')
        if category_id:
            products = products.filter(category_id=category_id)

        # ── Filter by price range ──
        min_price = request.query_params.get('min_price')
        max_price = request.query_params.get('max_price')
        if min_price:
            products = products.filter(price__gte=float(min_price))
        if max_price:
            products = products.filter(price__lte=float(max_price))

        # ── Filter by stock availability ──
        in_stock = request.query_params.get('in_stock')
        if in_stock and in_stock.lower() == 'true':
            products = products.filter(stock__gt=0)

        # ── Filter by vendor ──
        vendor_id = request.query_params.get('vendor_id')
        if vendor_id:
            products = products.filter(vendor_id=vendor_id)

        # ── Ordering ──
        ordering = request.query_params.get('ordering', '-created_at')
        valid_orderings = ['price', '-price', 'name', '-name', 'created_at', '-created_at']
        if ordering in valid_orderings:
            products = products.order_by(ordering)
        else:
            products = products.order_by('-created_at')

        # ── Pagination ──
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 50))
        page_size = min(page_size, 100)  # Max 100 per page

        total = products.count()
        start = (page - 1) * page_size
        end = start + page_size
        paginated = products[start:end]

        return Response({
            'count': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
            'results': ProductSerializer(paginated, many=True).data,
        })

    def post(self, request):
        serializer = ProductCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Tạo product
        product = Product.objects.create(
            name=data['name'],
            description=data.get('description', ''),
            price=data['price'],
            stock=data['stock'],
            category_id=data['category_id'],
            vendor_id=data.get('vendor_id'),
            image=data.get('image', '')
        )

        # Tạo chi tiết theo domain (Chương 2 - 2.3.3)
        category = Category.objects.filter(id=data['category_id']).first()
        if category:
            cat_name = category.name.lower()
            if cat_name == 'book' and data.get('author'):
                Book.objects.create(
                    product=product,
                    author=data.get('author', ''),
                    publisher=data.get('publisher', ''),
                    isbn=data.get('isbn', '')
                )
            elif cat_name == 'electronics' and data.get('brand'):
                Electronics.objects.create(
                    product=product,
                    brand=data.get('brand', ''),
                    warranty=data.get('warranty', 0)
                )
            elif cat_name == 'fashion' and data.get('size'):
                Fashion.objects.create(
                    product=product,
                    size=data.get('size', ''),
                    color=data.get('color', '')
                )

        return Response(ProductSerializer(product).data, status=status.HTTP_201_CREATED)


class ProductDetailView(APIView):
    """
    GET /api/products/{id}/ - Chi tiết sản phẩm (public)
    PUT /api/products/{id}/ - Cập nhật sản phẩm (staff/admin)
    DELETE /api/products/{id}/ - Xóa sản phẩm (staff/admin)
    """

    def get_permissions(self):
        if self.request.method in ('PUT', 'DELETE'):
            return [IsStaffOrAdmin()]
        return [AllowAny()]

    def get(self, request, pk):
        try:
            product = Product.objects.select_related(
                'category', 'book', 'electronics', 'fashion'
            ).get(pk=pk)
        except Product.DoesNotExist:
            return Response({"detail": "Product not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(ProductSerializer(product).data)

    def put(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({"detail": "Product not found"}, status=status.HTTP_404_NOT_FOUND)

        old_price = product.price
        # Update only provided fields
        for field in ['name', 'description', 'price', 'stock', 'category_id', 'vendor_id', 'image', 'is_active']:
            if field in request.data:
                setattr(product, field, request.data[field])
        
        price_changed = 'price' in request.data and float(product.price) != float(old_price)
        product.save()

        if price_changed:
            try:
                from .kafka_producer import publish_price_update
                publish_price_update(product.id, product.price)
            except Exception as e:
                logger.error(f"Failed to publish price update for product {product.id}: {e}")

        return Response(ProductSerializer(product).data)


    def delete(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
            product.is_active = False  # Soft delete
            product.save()
            return Response({"detail": "Product deactivated"}, status=status.HTTP_200_OK)
        except Product.DoesNotExist:
            return Response({"detail": "Product not found"}, status=status.HTTP_404_NOT_FOUND)


# ── Stock Management APIs (called by order-service) ──

class StockCheckView(APIView):
    """GET /api/products/{id}/check-stock?quantity=2 - Kiểm tra tồn kho"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        quantity = int(request.query_params.get('quantity', 1))
        try:
            product = Product.objects.get(pk=pk, is_active=True)
        except Product.DoesNotExist:
            return Response({"available": False, "detail": "Product not found"}, status=status.HTTP_404_NOT_FOUND)

        return Response({
            "product_id": product.id,
            "name": product.name,
            "available": product.stock >= quantity,
            "current_stock": product.stock,
            "requested": quantity,
        })


class StockDeductView(APIView):
    """POST /api/products/{id}/deduct-stock - Trừ tồn kho khi đặt hàng"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        serializer = StockActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quantity = serializer.validated_data['quantity']

        try:
            product = Product.objects.get(pk=pk, is_active=True)
        except Product.DoesNotExist:
            return Response({"detail": "Product not found"}, status=status.HTTP_404_NOT_FOUND)

        if product.stock < quantity:
            return Response({
                "detail": f"Không đủ tồn kho. Còn {product.stock}, yêu cầu {quantity}",
                "available": product.stock,
                "requested": quantity,
            }, status=status.HTTP_400_BAD_REQUEST)

        product.stock = F('stock') - quantity
        product.save(update_fields=['stock', 'updated_at'])
        product.refresh_from_db()

        return Response({
            "product_id": product.id,
            "deducted": quantity,
            "remaining_stock": product.stock,
        })


class StockRestoreView(APIView):
    """POST /api/products/{id}/restore-stock - Hoàn tồn kho khi hủy đơn"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        serializer = StockActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quantity = serializer.validated_data['quantity']

        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({"detail": "Product not found"}, status=status.HTTP_404_NOT_FOUND)

        product.stock = F('stock') + quantity
        product.save(update_fields=['stock', 'updated_at'])
        product.refresh_from_db()

        return Response({
            "product_id": product.id,
            "restored": quantity,
            "current_stock": product.stock,
        })


class BulkDeductStockView(APIView):
    """
    POST /api/products/bulk-deduct-stock
    Deduct stock cho nhiều sản phẩm trong 1 request. Dùng DB Transaction.
    Body: {"items": [{"product_id": 1, "quantity": 2}, ...]}
    """
    permission_classes = [IsAuthenticated] # Internal

    def post(self, request):
        items = request.data.get('items', [])
        if not items:
            return Response({"detail": "Danh sách items trống"}, status=status.HTTP_400_BAD_REQUEST)

        product_ids = [item['product_id'] for item in items]
        
        from django.db import transaction
        with transaction.atomic():
            # select_for_update khóa row cho đến khi transaction kết thúc
            products = Product.objects.select_for_update().filter(id__in=product_ids)
            product_map = {p.id: p for p in products}

            products_to_update = []
            for item in items:
                pid = item['product_id']
                qty = item['quantity']
                
                if pid not in product_map:
                    return Response({"detail": f"Sản phẩm {pid} không tồn tại"}, status=status.HTTP_404_NOT_FOUND)
                
                p = product_map[pid]
                if p.stock < qty:
                    return Response({
                        "detail": f"Sản phẩm {p.name} không đủ tồn kho (Còn {p.stock}, Yêu cầu {qty})",
                        "error_code": "STOCK_INSUFFICIENT"
                    }, status=status.HTTP_400_BAD_REQUEST)
                
                p.stock -= qty
                products_to_update.append(p)
            
            Product.objects.bulk_update(products_to_update, ['stock'])
        
        return Response({"detail": "Trừ tồn kho hàng loạt thành công"})


class BulkRestoreStockView(APIView):
    """
    POST /api/products/bulk-restore-stock
    Hoàn tồn kho cho nhiều sản phẩm trong 1 request. Dùng DB Transaction.
    Body: {"items": [{"product_id": 1, "quantity": 2}, ...]}
    """
    permission_classes = [IsAuthenticated] # Internal

    def post(self, request):
        items = request.data.get('items', [])
        if not items:
            return Response({"detail": "Danh sách items trống"}, status=status.HTTP_400_BAD_REQUEST)

        product_ids = [item['product_id'] for item in items]
        
        from django.db import transaction
        with transaction.atomic():
            products = Product.objects.select_for_update().filter(id__in=product_ids)
            product_map = {p.id: p for p in products}

            products_to_update = []
            for item in items:
                pid = item['product_id']
                qty = item['quantity']
                
                if pid not in product_map:
                    return Response({"detail": f"Sản phẩm {pid} không tồn tại"}, status=status.HTTP_404_NOT_FOUND)
                
                p = product_map[pid]
                p.stock += qty
                products_to_update.append(p)
            
            Product.objects.bulk_update(products_to_update, ['stock'])
        
        return Response({"detail": "Hoàn tồn kho hàng loạt thành công"})
