import os
import django
import random

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from products.models import Category, Product

print("Clearing old products...")
Category.objects.all().delete()
Product.objects.all().delete()

print("Creating Categories...")
cat_watch = Category.objects.create(name="Đồng hồ Thụy Sĩ")
cat_bag = Category.objects.create(name="Túi xách Luxury")
cat_perfume = Category.objects.create(name="Nước hoa Niche")

vendors = [2, 3, 4] # Giả định ID của vendors từ user-service

mock_products = [
    {"name": "Rolex Submariner", "cat": cat_watch, "price": 350000000, "image": "https://images.unsplash.com/photo-1523170335258-f5ed11844a49?w=600"},
    {"name": "Omega Speedmaster", "cat": cat_watch, "price": 180000000, "image": "https://images.unsplash.com/photo-1524805444758-089113d48a6d?w=600"},
    {"name": "Patek Philippe Nautilus", "cat": cat_watch, "price": 2500000000, "image": "https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=600"},
    {"name": "Hermès Birkin 25", "cat": cat_bag, "price": 600000000, "image": "https://images.unsplash.com/photo-1584916201218-f4242ceb4809?w=600"},
    {"name": "Chanel Classic Flap", "cat": cat_bag, "price": 280000000, "image": "https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=600"}, # Reusing img for demo
    {"name": "Dior Saddle Bag", "cat": cat_bag, "price": 120000000, "image": "https://images.unsplash.com/photo-1584916201218-f4242ceb4809?w=600"},
    {"name": "Creed Aventus 100ml", "cat": cat_perfume, "price": 9500000, "image": "https://images.unsplash.com/photo-1594035910387-fea47794261f?w=600"},
    {"name": "Le Labo Santal 33", "cat": cat_perfume, "price": 8200000, "image": "https://images.unsplash.com/photo-1588405748880-12d1d2a59f75?w=600"},
    {"name": "Maison Francis Kurkdjian Baccarat", "cat": cat_perfume, "price": 12500000, "image": "https://images.unsplash.com/photo-1594035910387-fea47794261f?w=600"}
]

print("Creating Products...")
for p in mock_products:
    prod = Product.objects.create(
        name=p['name'],
        description=f"Sản phẩm {p['name']} chính hãng, fullbox.",
        price=p['price'],
        stock=random.randint(5, 50),
        category=p['cat'],
        vendor_id=random.choice(vendors),
        image=p['image']
    )
    print("=> Created Product:", prod.name)

print("--- PRODUCT SEEDING COMPLETED ---")
