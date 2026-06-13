import json
import os
# pyrefly: ignore [missing-import]
from django.core.management.base import BaseCommand
# pyrefly: ignore [missing-import]
from django.db import transaction
from products.models import Product, Category, Book, Electronics, Fashion

class Command(BaseCommand):
    help = "Seeds products and categories into the PostgreSQL database from sample_products.json"

    def handle(self, *args, **options):
        # Resolve path to sample_products.json in ai_service
        # This file is located at: microservice/tieuluan/ai_service/app/data/sample_products.json
        # This script is at: microservice/tieuluan/product-service/products/management/commands/seed_products.py
        current_file_path = os.path.abspath(__file__)
        commands_dir = os.path.dirname(current_file_path)
        management_dir = os.path.dirname(commands_dir)
        products_app_dir = os.path.dirname(management_dir)
        product_service_dir = os.path.dirname(products_app_dir)
        root_dir = os.path.dirname(product_service_dir)

        json_path = os.path.join(root_dir, "ai_service", "app", "data", "sample_products.json")

        if not os.path.exists(json_path):
            self.stdout.write(self.style.ERROR(f"File not found at {json_path}"))
            return

        self.stdout.write(f"Reading product catalog from {json_path}...")
        with open(json_path, "r", encoding="utf-8") as f:
            products_data = json.load(f)

        self.stdout.write(f"Found {len(products_data)} products to import.")

        with transaction.atomic():
            imported_categories = {}
            imported_products_count = 0
            
            # Step 1: Create Categories
            for p_data in products_data:
                cat_name = p_data.get("category")
                cat_id = p_data.get("category_id")
                if cat_name and cat_id not in imported_categories:
                    category, created = Category.objects.update_or_create(
                        id=cat_id,
                        defaults={"name": cat_name}
                    )
                    imported_categories[cat_id] = category
                    action = "Created" if created else "Updated"
                    self.stdout.write(f"Category: {action} {cat_name} (ID: {cat_id})")

            # Step 2: Create Products
            for p_data in products_data:
                pid = p_data["id"]
                name = p_data["name"]
                description = p_data.get("description", "")
                price = p_data.get("price", 0.0)
                cat_id = p_data.get("category_id")
                category = imported_categories.get(cat_id)

                if not category:
                    self.stdout.write(self.style.WARNING(f"Skipping product ID {pid} - missing category ID {cat_id}"))
                    continue

                # Create/Update Product
                product, created = Product.objects.update_or_create(
                    id=pid,
                    defaults={
                        "name": name,
                        "description": description,
                        "price": price,
                        "stock": 100,  # Seed default stock
                        "category": category,
                        "vendor_id": 1,
                        "is_active": True
                    }
                )
                imported_products_count += 1

                # Determine product type based on category name or ID
                cat_name = category.name.lower()
                if "sách" in cat_name or "book" in cat_name or cat_id == 9:
                    # Book
                    author = p_data.get("author", "Nhiều tác giả")
                    publisher = p_data.get("publisher", "NXB Văn Học")
                    isbn = p_data.get("isbn", "1234567890123")
                    
                    Book.objects.update_or_create(
                        product=product,
                        defaults={
                            "author": author,
                            "publisher": publisher,
                            "isbn": isbn
                        }
                    )
                    # Clean up other subtypes if they exist
                    Electronics.objects.filter(product=product).delete()
                    Fashion.objects.filter(product=product).delete()
                    
                elif "thời trang" in cat_name or "fashion" in cat_name or cat_id == 10:
                    # Fashion
                    size = p_data.get("size", "Free Size")
                    color = p_data.get("color", "Nhiều màu")
                    
                    Fashion.objects.update_or_create(
                        product=product,
                        defaults={
                            "size": size,
                            "color": color
                        }
                    )
                    # Clean up other subtypes
                    Electronics.objects.filter(product=product).delete()
                    Book.objects.filter(product=product).delete()
                    
                else:
                    # Electronics
                    first_word = name.split()[0] if name else "Generic"
                    clean_brand = first_word
                    if first_word.lower() in ["laptop", "điện", "tai", "màn", "chuột", "bàn", "sạc", "cáp", "đế", "loa", "micro", "vòng", "đồng", "cặp", "hệ", "bộ"]:
                        words = name.split()
                        if len(words) > 1:
                            clean_brand = words[1]
                            if clean_brand.lower() in ["thoại", "nghe", "hình", "phím", "dự", "tản", "không", "đeo", "hồ", "định", "tử", "di", "thanh", "chiếu", "giải"]:
                                clean_brand = words[2] if len(words) > 2 else "Generic"

                    clean_brand = clean_brand.strip(",.()-\"")

                    Electronics.objects.update_or_create(
                        product=product,
                        defaults={
                            "brand": clean_brand,
                            "warranty": 12
                        }
                    )
                    # Clean up other subtypes
                    Book.objects.filter(product=product).delete()
                    Fashion.objects.filter(product=product).delete()

            self.stdout.write(self.style.SUCCESS(
                f"Successfully seeded {len(imported_categories)} categories and {imported_products_count} products (Book, Fashion, and Electronics details) into PostgreSQL."
            ))
