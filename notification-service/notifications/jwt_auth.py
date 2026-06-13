"""
Shared JWT Authentication module for microservices.
Verifies JWT tokens issued by user-service using the shared secret key.

Usage in views:
    from products.jwt_auth import ServiceJWTAuthentication, IsAdmin, IsStaffOrAdmin

    class MyView(APIView):
        authentication_classes = [ServiceJWTAuthentication]
        permission_classes = [IsStaffOrAdmin]
"""
import os
import logging

import jwt
from rest_framework.authentication import BaseAuthentication
from rest_framework.permissions import BasePermission
from rest_framework.exceptions import AuthenticationFailed

logger = logging.getLogger(__name__)

JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'ecom-shared-jwt-secret-2026')
JWT_ALGORITHM = 'HS256'
SERVICE_API_KEY = os.getenv('SERVICE_API_KEY', 'internal-service-key-2026')


class JWTUser:
    """Lightweight user object reconstructed from JWT payload."""

    def __init__(self, payload):
        self.id = payload.get('user_id')
        self.user_id = payload.get('user_id')
        self.role = payload.get('role', 'customer')
        self.username = payload.get('username', '')
        self.is_authenticated = True
        self.is_service = payload.get('is_service', False)

    def __str__(self):
        return f"{self.username} (role={self.role})"


class ServiceJWTAuthentication(BaseAuthentication):
    """
    DRF Authentication class that verifies JWT tokens.
    Also supports service-to-service calls via X-Service-Key header.
    """

    def authenticate(self, request):
        # 1. Check service-to-service key first
        service_key = request.META.get('HTTP_X_SERVICE_KEY', '')
        if service_key and service_key == SERVICE_API_KEY:
            return (JWTUser({
                'user_id': 0,
                'role': 'service',
                'username': 'internal-service',
                'is_service': True,
            }), None)

        # 2. Check JWT Bearer token
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth_header.startswith('Bearer '):
            return None

        token = auth_header[7:]
        try:
            payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
            return (JWTUser(payload), token)
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Token đã hết hạn')
        except jwt.InvalidTokenError as e:
            raise AuthenticationFailed(f'Token không hợp lệ: {str(e)}')


# ── Permission Classes ──

class IsAuthenticated(BasePermission):
    """Requires valid JWT token (any role)."""

    def has_permission(self, request, view):
        return (
            hasattr(request.user, 'is_authenticated')
            and request.user.is_authenticated
        )


class IsAdmin(BasePermission):
    """Requires admin role."""

    def has_permission(self, request, view):
        return (
            hasattr(request.user, 'role')
            and request.user.role == 'admin'
        )


class IsStaffOrAdmin(BasePermission):
    """Requires staff, vendor, or admin role."""

    def has_permission(self, request, view):
        return (
            hasattr(request.user, 'role')
            and request.user.role in ('admin', 'staff', 'vendor', 'service')
        )


class IsOwnerOrAdmin(BasePermission):
    """
    For endpoints with user_id parameter.
    Allows access if:
    - User is admin/staff/service
    - Or the user_id in request matches the token's user_id
    """

    def has_permission(self, request, view):
        if not hasattr(request.user, 'role'):
            return False
        if request.user.role in ('admin', 'staff', 'service'):
            return True
        # Check user_id from query params or body
        user_id = (
            request.query_params.get('user_id')
            or request.data.get('user_id')
        )
        if user_id:
            return str(request.user.user_id) == str(user_id)
        return True
