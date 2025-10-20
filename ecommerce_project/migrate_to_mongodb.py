"""
Migrate e-commerce data from SQLite to MongoDB
Run this after switching to MongoDB views
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce_site.settings')
django.setup()

from shop.models import Category as SQLiteCategory, Product as SQLiteProduct
from shop.mongo_models import Category as MongoCategory, Product as MongoProduct


def migrate_data():
    """Migrate categories and products from SQLite to MongoDB"""
    print("Migrating data from SQLite to MongoDB...")
    print("=" * 50)

    # Migrate Categories
    print("\n[*] Migrating Categories...")
    sqlite_categories = SQLiteCategory.objects.all()
    category_map = {}  # Map SQLite IDs to MongoDB IDs

    for sqlite_cat in sqlite_categories:
        mongo_cat = MongoCategory(
            name=sqlite_cat.name,
            slug=sqlite_cat.slug,
            description=sqlite_cat.description,
            created_at=sqlite_cat.created_at,
            updated_at=sqlite_cat.updated_at
        )
        mongo_cat.save()
        category_map[sqlite_cat.id] = str(mongo_cat._id)
        print(f"  [OK] {sqlite_cat.name} -> MongoDB ID: {mongo_cat.id}")

    print(f"\nMigrated {len(category_map)} categories")

    # Migrate Products
    print("\n[*] Migrating Products...")
    sqlite_products = SQLiteProduct.objects.all()
    product_count = 0

    for sqlite_prod in sqlite_products:
        # Get MongoDB category ID
        mongo_category_id = category_map.get(sqlite_prod.category_id)

        mongo_prod = MongoProduct(
            category_id=mongo_category_id,
            name=sqlite_prod.name,
            slug=sqlite_prod.slug,
            description=sqlite_prod.description,
            price=float(sqlite_prod.price),
            stock=sqlite_prod.stock,
            available=sqlite_prod.available,
            image_url=sqlite_prod.image_url or '',
            created_at=sqlite_prod.created_at,
            updated_at=sqlite_prod.updated_at
        )
        mongo_prod.save()
        product_count += 1
        print(f"  [OK] {sqlite_prod.name} -> MongoDB ID: {mongo_prod.id}")

    print(f"\nMigrated {product_count} products")

    print("\n" + "=" * 50)
    print("[SUCCESS] Migration Complete!")
    print("\nSummary:")
    print(f"  - Categories: {len(category_map)}")
    print(f"  - Products: {product_count}")
    print("\nYou can now:")
    print("  1. Restart the server if it's running")
    print("  2. Visit http://localhost:8000")
    print("  3. Data is now served from MongoDB!")


if __name__ == '__main__':
    migrate_data()
