from django.urls import path
from . import views

urlpatterns = [
    path('stats', views.OrderStatsView.as_view(), name='order-stats'),
    path('create', views.OrderCreateView.as_view(), name='order-create'),
    path('<int:pk>/cancel', views.OrderCancelView.as_view(), name='order-cancel'),
    path('<int:pk>/status', views.OrderStatusUpdateView.as_view(), name='order-status-update'),
    path('<int:pk>/', views.OrderDetailView.as_view(), name='order-detail'),
    path('', views.OrderListView.as_view(), name='order-list'),
]
