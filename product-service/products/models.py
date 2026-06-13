from django.db import models


class Category(models.Model):
    """
    Category model theo Chương 2 - Mục 2.3.2
    """
    name = models.CharField(max_length=100)

    class Meta:
        db_table = 'category'

    def __str__(self):
        return self.name


class Product(models.Model):
    """
    Product model theo Chương 2 - Mục 2.3.2
    """
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    price = models.FloatField()
    stock = models.IntegerField()
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    vendor_id = models.IntegerField(null=True, blank=True, help_text='ID of the vendor/seller who owns this product')
    image = models.CharField(max_length=500, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'product'

    def __str__(self):
        return self.name


class Book(models.Model):
    """
    Book model theo Chương 2 - Mục 2.3.3
    """
    product = models.OneToOneField(Product, on_delete=models.CASCADE)
    author = models.CharField(max_length=255)
    publisher = models.CharField(max_length=255)
    isbn = models.CharField(max_length=20)

    class Meta:
        db_table = 'book'

    def __str__(self):
        return f"Book: {self.product.name}"


class Electronics(models.Model):
    """
    Electronics model theo Chương 2 - Mục 2.3.3
    """
    product = models.OneToOneField(Product, on_delete=models.CASCADE)
    brand = models.CharField(max_length=100)
    warranty = models.IntegerField()

    class Meta:
        db_table = 'electronics'

    def __str__(self):
        return f"Electronics: {self.product.name}"


class Fashion(models.Model):
    """
    Fashion model theo Chương 2 - Mục 2.3.3
    """
    product = models.OneToOneField(Product, on_delete=models.CASCADE)
    size = models.CharField(max_length=10)
    color = models.CharField(max_length=50)

    class Meta:
        db_table = 'fashion'

    def __str__(self):
        return f"Fashion: {self.product.name}"
