import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from users.models import User, VendorProfile
from django.contrib.auth.hashers import make_password

print("Clearing old data...")
User.objects.all().delete()

print("Creating System Admin...")
admin = User.objects.create(
    username='admin',
    email='admin@phucstore.com',
    password=make_password('admin123'),
    role='admin',
    is_staff=True,
    is_superuser=True
)
print("=> Created Admin:", admin.username)

print("Creating Vendors...")
# Giả sử vendor IDs = 2, 3, 4 (do admin là ID 1, mặc dù ID có thể là auto increment)
for i in range(1, 4):
    v = User.objects.create(
        username=f'vendor{i}',
        email=f'vendor{i}@phucstore.com',
        password=make_password('vendor123'),
        role='vendor'
    )
    VendorProfile.objects.create(
        user=v,
        brand_name=f'Artisan Store {i}',
        bio=f'Chuyên gia cung cấp các sản phẩm cao cấp phân khúc Luxury {i}.',
        logo_url='https://images.unsplash.com/photo-1542204165-65bf26472b9b?w=200'
    )
    print("=> Created Vendor:", v.username, "(ID:", v.id, ")")

print("Creating Customers...")
for i in range(1, 6):
    c = User.objects.create(
        username=f'customer{i}',
        email=f'customer{i}@phucstore.com',
        password=make_password('user123'),
        role='customer'
    )
    print("=> Created Customer:", c.username)

print("--- USER SEEDING COMPLETED ---")
