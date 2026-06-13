from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Notification
from .serializers import NotificationSerializer
from .jwt_auth import IsAuthenticated, IsAdmin


class NotificationListView(APIView):
    """GET /api/notifications/ — Danh sách notification của user đang login"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_id = request.user.user_id
        notifications = Notification.objects.filter(user_id=user_id)

        # Filter by type
        noti_type = request.query_params.get('type')
        if noti_type:
            notifications = notifications.filter(notification_type=noti_type)

        # Filter by read status
        is_read = request.query_params.get('is_read')
        if is_read is not None:
            notifications = notifications.filter(is_read=is_read.lower() == 'true')

        return Response(NotificationSerializer(notifications, many=True).data)


class NotificationUnreadCountView(APIView):
    """GET /api/notifications/unread-count — Số notification chưa đọc"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        count = Notification.objects.filter(
            user_id=request.user.user_id, is_read=False
        ).count()
        return Response({"unread_count": count})


class NotificationMarkReadView(APIView):
    """PUT /api/notifications/<id>/read — Đánh dấu đã đọc"""
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            noti = Notification.objects.get(pk=pk, user_id=request.user.user_id)
        except Notification.DoesNotExist:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        noti.is_read = True
        noti.save(update_fields=['is_read'])
        return Response(NotificationSerializer(noti).data)


class NotificationMarkAllReadView(APIView):
    """PUT /api/notifications/read-all — Đánh dấu tất cả đã đọc"""
    permission_classes = [IsAuthenticated]

    def put(self, request):
        updated = Notification.objects.filter(
            user_id=request.user.user_id, is_read=False
        ).update(is_read=True)
        return Response({"detail": f"Đã đánh dấu {updated} thông báo là đã đọc"})


class NotificationAdminListView(APIView):
    """GET /api/notifications/admin — Admin xem tất cả notifications"""
    permission_classes = [IsAdmin]

    def get(self, request):
        notifications = Notification.objects.all()

        user_id = request.query_params.get('user_id')
        if user_id:
            notifications = notifications.filter(user_id=user_id)

        noti_type = request.query_params.get('type')
        if noti_type:
            notifications = notifications.filter(notification_type=noti_type)

        return Response(NotificationSerializer(notifications, many=True).data)
