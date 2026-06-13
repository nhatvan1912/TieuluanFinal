from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from django.db.models import Avg, Count
from .models import Review, ReviewReply
from .serializers import (
    ReviewSerializer, ReviewCreateSerializer,
    ReviewReplySerializer, ReviewReplyCreateSerializer,
)
from .jwt_auth import IsAuthenticated, IsStaffOrAdmin, IsAdmin


class ReviewCreateView(APIView):
    """
    POST /api/reviews/ - Tạo review cho sản phẩm
    Yêu cầu:
    - Đăng nhập
    - Mỗi user chỉ review 1 lần/sản phẩm
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_id = request.user.user_id
        username = request.user.username
        product_id = serializer.validated_data['product_id']

        # Kiểm tra đã review chưa
        if Review.objects.filter(user_id=user_id, product_id=product_id).exists():
            return Response(
                {"detail": "Bạn đã đánh giá sản phẩm này rồi"},
                status=status.HTTP_400_BAD_REQUEST
            )

        review = Review.objects.create(
            user_id=user_id,
            username=username,
            product_id=product_id,
            order_id=serializer.validated_data.get('order_id'),
            rating=serializer.validated_data['rating'],
            comment=serializer.validated_data.get('comment', ''),
        )

        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


class ReviewListByProductView(APIView):
    """
    GET /api/reviews/product/<product_id>/ - Danh sách reviews cho 1 sản phẩm (public)
    Query params:
      ?rating=5        — lọc theo số sao
      ?ordering=-rating — sắp xếp
    """
    permission_classes = [AllowAny]

    def get(self, request, product_id):
        reviews = Review.objects.filter(
            product_id=product_id, is_active=True
        )

        # Filter by rating
        rating = request.query_params.get('rating')
        if rating:
            reviews = reviews.filter(rating=int(rating))

        # Ordering
        ordering = request.query_params.get('ordering', '-created_at')
        valid_orderings = ['created_at', '-created_at', 'rating', '-rating']
        if ordering in valid_orderings:
            reviews = reviews.order_by(ordering)

        return Response(ReviewSerializer(reviews, many=True).data)


class ReviewSummaryView(APIView):
    """
    GET /api/reviews/product/<product_id>/summary - Thống kê đánh giá (public)
    Returns: avg_rating, total_reviews, rating_distribution (1★ → 5★)
    """
    permission_classes = [AllowAny]

    def get(self, request, product_id):
        reviews = Review.objects.filter(product_id=product_id, is_active=True)
        total = reviews.count()

        if total == 0:
            return Response({
                "product_id": product_id,
                "avg_rating": 0,
                "total_reviews": 0,
                "distribution": {str(i): 0 for i in range(1, 6)},
            })

        avg_rating = reviews.aggregate(avg=Avg('rating'))['avg'] or 0
        distribution = {}
        for i in range(1, 6):
            distribution[str(i)] = reviews.filter(rating=i).count()

        return Response({
            "product_id": product_id,
            "avg_rating": round(avg_rating, 1),
            "total_reviews": total,
            "distribution": distribution,
        })


class ReviewDetailView(APIView):
    """
    GET /api/reviews/<id>/ - Chi tiết review
    PUT /api/reviews/<id>/ - Sửa review (chỉ owner)
    DELETE /api/reviews/<id>/ - Xóa review (owner hoặc admin)
    """

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request, pk):
        try:
            review = Review.objects.get(pk=pk)
        except Review.DoesNotExist:
            return Response({"detail": "Review not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(ReviewSerializer(review).data)

    def put(self, request, pk):
        try:
            review = Review.objects.get(pk=pk)
        except Review.DoesNotExist:
            return Response({"detail": "Review not found"}, status=status.HTTP_404_NOT_FOUND)

        # Chỉ owner mới sửa được
        if review.user_id != request.user.user_id:
            return Response({"detail": "Chỉ chủ review mới được sửa"}, status=status.HTTP_403_FORBIDDEN)

        if 'rating' in request.data:
            rating = int(request.data['rating'])
            if 1 <= rating <= 5:
                review.rating = rating
        if 'comment' in request.data:
            review.comment = request.data['comment']

        review.save()
        return Response(ReviewSerializer(review).data)

    def delete(self, request, pk):
        try:
            review = Review.objects.get(pk=pk)
        except Review.DoesNotExist:
            return Response({"detail": "Review not found"}, status=status.HTTP_404_NOT_FOUND)

        # Owner hoặc admin
        if review.user_id != request.user.user_id and request.user.role not in ('admin', 'staff'):
            return Response({"detail": "Không có quyền xóa review này"}, status=status.HTTP_403_FORBIDDEN)

        review.is_active = False
        review.save()
        return Response({"detail": "Review đã bị ẩn"})


class ReviewReplyView(APIView):
    """
    POST /api/reviews/<review_id>/reply - Staff/Admin phản hồi review
    """
    permission_classes = [IsStaffOrAdmin]

    def post(self, request, review_id):
        try:
            review = Review.objects.get(pk=review_id)
        except Review.DoesNotExist:
            return Response({"detail": "Review not found"}, status=status.HTTP_404_NOT_FOUND)

        serializer = ReviewReplyCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        reply = ReviewReply.objects.create(
            review=review,
            user_id=request.user.user_id,
            username=request.user.username,
            message=serializer.validated_data['message'],
        )

        return Response(ReviewReplySerializer(reply).data, status=status.HTTP_201_CREATED)


class ReviewMyListView(APIView):
    """GET /api/reviews/my - Danh sách review của user đang login"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        reviews = Review.objects.filter(user_id=request.user.user_id)
        return Response(ReviewSerializer(reviews, many=True).data)


class ReviewAdminListView(APIView):
    """
    GET /api/reviews/admin - Tất cả reviews (admin)
    ?product_id=1&user_id=2&rating=5
    """
    permission_classes = [IsAdmin]

    def get(self, request):
        reviews = Review.objects.all()

        product_id = request.query_params.get('product_id')
        if product_id:
            reviews = reviews.filter(product_id=product_id)

        user_id = request.query_params.get('user_id')
        if user_id:
            reviews = reviews.filter(user_id=user_id)

        rating = request.query_params.get('rating')
        if rating:
            reviews = reviews.filter(rating=int(rating))

        return Response(ReviewSerializer(reviews, many=True).data)
