from django.urls import path
from . import views

urlpatterns = [
    path('create', views.ShipmentCreateView.as_view(), name='shipment-create'),
    path('track', views.ShipmentTrackingView.as_view(), name='shipment-track'),
    path('status', views.ShipmentStatusView.as_view(), name='shipment-status'),
    path('calculate-fee', views.ShippingFeeCalculateView.as_view(), name='shipping-fee-calculate'),
    path('webhook/simulate', views.WebhookSimulateView.as_view(), name='webhook-simulate'),
    path('', views.ShipmentListView.as_view(), name='shipment-list'),
]
