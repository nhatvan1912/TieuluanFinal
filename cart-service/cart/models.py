from django.db import models


class Cart(models.Model):
    """
    Cart model theo Chương 2 - Mục 2.5.1
    """
    user_id = models.IntegerField()

    class Meta:
        db_table = 'cart'

    def __str__(self):
        return f"Cart #{self.id} - User {self.user_id}"


class CartItem(models.Model):
    """
    CartItem model theo Chương 2 - Mục 2.5.1
    """
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product_id = models.IntegerField()
    vendor_id = models.IntegerField(null=True, blank=True)
    quantity = models.IntegerField(default=1)
    price = models.FloatField(default=0.0)

    class Meta:
        db_table = 'cart_item'

    def __str__(self):
        return f"CartItem - Product {self.product_id} x {self.quantity} - Price {self.price}"

