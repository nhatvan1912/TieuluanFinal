from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    User model theo Chương 2 - Mục 2.4.2
    Phân loại: admin, vendor, customer
    """
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('staff', 'Staff'),
        ('vendor', 'Vendor'),
        ('shipper', 'Shipper'),
        ('customer', 'Customer'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        db_table = 'user'

    def __str__(self):
        return f"{self.username} ({self.role})"

class VendorProfile(models.Model):
    """
    Profile for Artisan/Vendor with storytelling elements.
    Linked 1-1 to User.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='vendor_profile')
    brand_name = models.CharField(max_length=255)
    bio = models.TextField(blank=True, null=True, help_text="Story of the artisan/brand")
    logo_url = models.URLField(max_length=500, blank=True, null=True)
    website = models.URLField(max_length=500, blank=True, null=True)

    class Meta:
        db_table = 'vendor_profile'

    def __str__(self):
        return self.brand_name
