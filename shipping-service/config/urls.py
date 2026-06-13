from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

def health(request):
    return JsonResponse({"status": "ok", "service": "Shipping Service"})

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/shipping/', include('shipping.urls')),
    path('api/shipping/health', health),
]
