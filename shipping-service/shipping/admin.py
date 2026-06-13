from django.contrib import admin
from .models import Shipment

@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'order_id', 'address', 'status', 'created_at')
    list_filter = ('status',)
