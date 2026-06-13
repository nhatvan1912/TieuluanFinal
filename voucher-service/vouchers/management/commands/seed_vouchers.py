from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from vouchers.models import Voucher


class Command(BaseCommand):
    help = 'Create demo vouchers'

    def handle(self, *args, **options):
        now = timezone.now()
        demos = [
            {
                'code': 'WELCOME10',
                'description': 'Giảm 10% cho khách hàng mới',
                'discount_type': 'percentage',
                'discount_value': 10,
                'max_discount': 50,
                'min_order_amount': 100,
                'usage_limit': 1000,
                'valid_from': now,
                'valid_to': now + timedelta(days=90),
            },
            {
                'code': 'SAVE20',
                'description': 'Giảm 20% đơn từ $200',
                'discount_type': 'percentage',
                'discount_value': 20,
                'max_discount': 100,
                'min_order_amount': 200,
                'usage_limit': 500,
                'valid_from': now,
                'valid_to': now + timedelta(days=60),
            },
            {
                'code': 'FLAT5',
                'description': 'Giảm thẳng $5',
                'discount_type': 'fixed',
                'discount_value': 5,
                'min_order_amount': 50,
                'usage_limit': 200,
                'valid_from': now,
                'valid_to': now + timedelta(days=30),
            },
        ]

        for d in demos:
            obj, created = Voucher.objects.get_or_create(
                code=d['code'], defaults=d
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created voucher: {d['code']}"))
            else:
                self.stdout.write(self.style.WARNING(f"Voucher {d['code']} already exists"))

        self.stdout.write(self.style.SUCCESS('Seed vouchers completed!'))
