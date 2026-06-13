from django.contrib import admin
from .models import Category, Product, Book, Electronics, Fashion

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'price', 'stock', 'category')
    list_filter = ('category',)

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('product', 'author', 'publisher', 'isbn')

@admin.register(Electronics)
class ElectronicsAdmin(admin.ModelAdmin):
    list_display = ('product', 'brand', 'warranty')

@admin.register(Fashion)
class FashionAdmin(admin.ModelAdmin):
    list_display = ('product', 'size', 'color')
