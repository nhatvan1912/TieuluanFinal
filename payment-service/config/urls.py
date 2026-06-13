from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

def health(request):
    return JsonResponse({"status": "ok", "service": "Payment Service"})

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/payment/', include('payment.urls')),
    path('api/payment/health', health),
]
