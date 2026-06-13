from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

def health(request):
    return JsonResponse({"status": "ok", "service": "Voucher Service"})

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/vouchers/', include('vouchers.urls')),
    path('api/vouchers/health', health),
]
