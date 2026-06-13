from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .models import User, VendorProfile
from .serializers import UserSerializer, UserRegisterSerializer, UserLoginSerializer, UserProfileUpdateSerializer


class RegisterView(APIView):
    """POST /api/users/auth/register - Đăng ký (Chương 2 - 2.4.4)"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """POST /api/users/auth/login - Đăng nhập (Chương 2 - 2.4.4)"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password']
        )
        if not user:
            return Response(
                {"detail": "Invalid username or password"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        refresh = RefreshToken.for_user(user)
        # Add custom claims so other services can verify role without DB access
        refresh['role'] = user.role
        refresh['username'] = user.username

        return Response({
            "access_token": str(refresh.access_token),
            "refresh_token": str(refresh),
            "token_type": "bearer",
            "user": UserSerializer(user).data
        })


class ProfileView(APIView):
    """GET/PUT /api/users/profile/me - Xem/Cập nhật profile"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def put(self, request):
        serializer = UserProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        
        # User fields
        if 'name' in serializer.validated_data:
            user.first_name = serializer.validated_data.pop('name')
        if 'phone' in serializer.validated_data:
            user.phone = serializer.validated_data.pop('phone')
        if 'address' in serializer.validated_data:
            user.address = serializer.validated_data.pop('address')
            
        user.save()

        # Vendor specific fields (Now mapped to staff for simplicity, or we can just leave it)
        if user.role in ('staff', 'vendor'):
            vendor_profile, created = VendorProfile.objects.get_or_create(user=user)
            if 'brand_name' in serializer.validated_data:
                vendor_profile.brand_name = serializer.validated_data['brand_name']
            if 'bio' in serializer.validated_data:
                vendor_profile.bio = serializer.validated_data['bio']
            if 'logo_url' in serializer.validated_data:
                vendor_profile.logo_url = serializer.validated_data['logo_url']
            if 'website' in serializer.validated_data:
                vendor_profile.website = serializer.validated_data['website']
            vendor_profile.save()

        return Response(UserSerializer(user).data)


class PublicVendorListView(APIView):
    """GET /api/users/vendors/ - Danh sách vendors cho frontend (Storytelling)"""
    permission_classes = [AllowAny]
    
    def get(self, request):
        vendors = User.objects.filter(role__in=['staff', 'vendor'])
        return Response(UserSerializer(vendors, many=True).data)

class PublicVendorDetailView(APIView):
    """GET /api/users/vendors/<id>/ - Chi tiết vendor"""
    permission_classes = [AllowAny]
    
    def get(self, request, pk):
        try:
            vendor = User.objects.get(pk=pk, role__in=['staff', 'vendor'])
            return Response(UserSerializer(vendor).data)
        except User.DoesNotExist:
            return Response({"detail": "Vendor not found"}, status=status.HTTP_404_NOT_FOUND)


class UserListView(APIView):
    """GET /api/users/ - Danh sách users (Chương 2 - 2.4.4)"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        users = User.objects.all()
        return Response(UserSerializer(users, many=True).data)


class UserDetailView(APIView):
    """GET/DELETE /api/users/<id>/ - Chi tiết/Xóa user (Admin)"""
    permission_classes = [IsAdminUser]

    def get(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(UserSerializer(user).data)

    def delete(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
            user.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except User.DoesNotExist:
            return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)


class UserRoleUpdateView(APIView):
    """PUT /api/users/<id>/role - Cập nhật role (Admin RBAC)"""
    permission_classes = [IsAdminUser]

    def put(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)

        new_role = request.data.get('role')
        valid_roles = ['admin', 'staff', 'vendor', 'shipper', 'customer']
        if new_role not in valid_roles:
            return Response({"detail": f"Invalid role. Must be one of: {', '.join(valid_roles)}"}, status=status.HTTP_400_BAD_REQUEST)

        user.role = new_role
        user.save()
        return Response(UserSerializer(user).data)


class TokenVerifyView(APIView):
    """
    GET /api/users/auth/verify - Xác thực token cho API Gateway (Nginx auth_request module).
    Nginx sẽ forward Authorization header đến endpoint này.
    Nếu hợp lệ -> trả về 200 OK + inject thông tin user vào response header (tuỳ chọn).
    Nếu không hợp lệ -> trả về 401 Unauthorized, Nginx chặn request.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        from rest_framework_simplejwt.authentication import JWTAuthentication
        from rest_framework.exceptions import AuthenticationFailed
        
        # 1. Bỏ qua xác thực cho internal service calls (dùng X-Service-Key)
        service_key = request.META.get('HTTP_X_SERVICE_KEY', '')
        if service_key and service_key == os.getenv('SERVICE_API_KEY', 'internal-service-key-2026'):
            return Response(status=status.HTTP_200_OK)

        # 2. Xác thực JWT Token
        try:
            auth = JWTAuthentication()
            header = auth.get_header(request)
            if header is None:
                raise AuthenticationFailed('Vui lòng cung cấp token đăng nhập')
            
            raw_token = auth.get_raw_token(header)
            if raw_token is None:
                raise AuthenticationFailed('Token không hợp lệ')
                
            validated_token = auth.get_validated_token(raw_token)
            user = auth.get_user(validated_token)
            
            # Trả về 200 OK để Nginx cho phép request đi tiếp.
            # (Có thể set header X-User-Id, X-User-Role để backend service sử dụng nếu Nginx cấu hình auth_request_set)
            response = Response(status=status.HTTP_200_OK)
            response['X-User-Id'] = str(user.id)
            response['X-User-Role'] = user.role
            return response
            
        except AuthenticationFailed as e:
            return Response({'detail': str(e)}, status=status.HTTP_401_UNAUTHORIZED)
        except Exception as e:
            return Response({'detail': 'Lỗi xác thực'}, status=status.HTTP_401_UNAUTHORIZED)
