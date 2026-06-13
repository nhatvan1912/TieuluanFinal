from django.urls import path
from . import views

urlpatterns = [
    path('available', views.VoucherAvailableView.as_view(), name='voucher-available'),
    path('apply', views.VoucherApplyView.as_view(), name='voucher-apply'),
    path('apply-multiple', views.VoucherApplyMultipleView.as_view(), name='voucher-apply-multiple'),
    path('use', views.VoucherUseView.as_view(), name='voucher-use'),
    path('release', views.VoucherReleaseView.as_view(), name='voucher-release'),
    path('history', views.VoucherUsageHistoryView.as_view(), name='voucher-history'),
    path('create', views.VoucherCreateView.as_view(), name='voucher-create'),
    path('<int:pk>/', views.VoucherDetailView.as_view(), name='voucher-detail'),
    path('', views.VoucherListView.as_view(), name='voucher-list'),
]
