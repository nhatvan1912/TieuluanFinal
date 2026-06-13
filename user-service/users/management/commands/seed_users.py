"""
Management command to create initial admin and customer accounts.
Run: python manage.py seed_users
"""
from django.core.management.base import BaseCommand
from users.models import User


class Command(BaseCommand):
    help = 'Create initial admin and customer accounts'

    def handle(self, *args, **options):
        # Admin account
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin',
                password='admin123',
                email='admin@phucartisan.com',
                first_name='Admin',
                role='admin',
            )
            self.stdout.write(self.style.SUCCESS('Created admin: admin / admin123'))
        else:
            self.stdout.write(self.style.WARNING('Admin already exists'))

        # Staff account
        if not User.objects.filter(username='staff1').exists():
            User.objects.create_user(
                username='staff1',
                password='staff123',
                email='staff@phucartisan.com',
                first_name='Staff User',
                role='staff',
            )
            self.stdout.write(self.style.SUCCESS('Created staff: staff1 / staff123'))
        else:
            self.stdout.write(self.style.WARNING('Staff already exists'))

        # Customer account
        if not User.objects.filter(username='user1').exists():
            User.objects.create_user(
                username='user1',
                password='user123',
                email='user@example.com',
                first_name='Nguyen Van A',
                role='customer',
            )
            self.stdout.write(self.style.SUCCESS('Created customer: user1 / user123'))
        else:
            self.stdout.write(self.style.WARNING('Customer already exists'))

        # Vendor account
        if not User.objects.filter(username='vendor1').exists():
            vendor_user = User.objects.create_user(
                username='vendor1',
                password='vendor123',
                email='vendor@phucartisan.com',
                first_name='Shop ABC',
                role='vendor',
            )
            from users.models import VendorProfile
            VendorProfile.objects.get_or_create(
                user=vendor_user,
                defaults={
                    'brand_name': 'Shop ABC Official',
                    'bio': 'Chuyên cung cấp sản phẩm chất lượng cao',
                }
            )
            self.stdout.write(self.style.SUCCESS('Created vendor: vendor1 / vendor123'))
        else:
            self.stdout.write(self.style.WARNING('Vendor already exists'))

        # Shipper account
        if not User.objects.filter(username='shipper1').exists():
            User.objects.create_user(
                username='shipper1',
                password='shipper123',
                email='shipper@delivery.com',
                first_name='Tran Van Ship',
                role='shipper',
            )
            self.stdout.write(self.style.SUCCESS('Created shipper: shipper1 / shipper123'))
        else:
            self.stdout.write(self.style.WARNING('Shipper already exists'))

        self.stdout.write(self.style.SUCCESS('Seed users completed!'))
