import os
import django
import random
from datetime import timedelta
from django.utils import timezone

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from orders.models import Order, OrderItem

print("Clearing old orders...")
Order.objects.all().delete()
OrderItem.objects.all().delete()

customers = [5, 6, 7, 8, 9]
vendors = [2, 3, 4]

# Giả lập danh sách ID trùng khớp với db của product-service để dễ demo
products_mock = [
    {"id": 1, "name": "Rolex Submariner", "price": 350000000, "vendor_id": 2},
    {"id": 2, "name": "Omega Speedmaster", "price": 180000000, "vendor_id": 2},
    {"id": 4, "name": "Hermès Birkin 25", "price": 600000000, "vendor_id": 3},
    {"id": 7, "name": "Creed Aventus 100ml", "price": 9500000, "vendor_id": 4},
]

print("Creating Orders...")
for i in range(35):
    c_id = random.choice(customers)
    p = random.choice(products_mock)
    v_id = p["vendor_id"]
    
    qty = random.randint(1, 2)
    total = p["price"] * qty
    
    status = random.choices(
        ['DELIVERED', 'COMPLETED', 'PENDING', 'CANCELLED'],
        weights=[50, 30, 10, 10],
        k=1
    )[0]
    
    order = Order.objects.create(
        user_id=c_id,
        total_price=total,
        final_price=total,
        status=status,
        shipping_address=f"{random.randint(10, 999)} Nguyễn Trãi, Thanh Xuân, Hà Nội",
        payment_method="COD",
        vendor_id=v_id,
        is_parent=False
    )
    
    # Backdate orders to simulate history
    order.created_at = timezone.now() - timedelta(days=random.randint(1, 30))
    order.save()
    
    OrderItem.objects.create(
        order=order,
        product_id=p["id"],
        product_name=p["name"],
        quantity=qty,
        price=p["price"]
    )
    
print("=> Created 35 historical orders")
print("--- ORDER SEEDING COMPLETED ---")
