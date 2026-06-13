from django.urls import path
from . import views

urlpatterns = [
    path('unread-count', views.NotificationUnreadCountView.as_view(), name='noti-unread-count'),
    path('read-all', views.NotificationMarkAllReadView.as_view(), name='noti-read-all'),
    path('admin', views.NotificationAdminListView.as_view(), name='noti-admin-list'),
    path('<int:pk>/read', views.NotificationMarkReadView.as_view(), name='noti-mark-read'),
    path('', views.NotificationListView.as_view(), name='noti-list'),
]
