from django.urls import path
from . import views

urlpatterns = [
    path('wallet/transactions', views.WalletTransactionListView.as_view(), name='wallet-transactions'),
    path('wallet', views.WalletBalanceView.as_view(), name='wallet-balance'),
    path('settle', views.OrderSettlementView.as_view(), name='payment-settle'),
    path('refund', views.PaymentRefundView.as_view(), name='payment-refund'),
    path('status', views.PaymentStatusView.as_view(), name='payment-status'),
    path('pay', views.PaymentPayView.as_view(), name='payment-pay'),
    path('', views.PaymentListView.as_view(), name='payment-list'),
]
