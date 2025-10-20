"""
Direct MongoDB setup script - bypasses Django migrations
Run this if migrations are failing
"""
import pymongo

# Connect to MongoDB
client = pymongo.MongoClient('mongodb://localhost:27017/')
db = client['ecommerce_db']

# Create collections
collections = [
    'django_migrations',
    'django_content_type',
    'auth_permission',
    'auth_group',
    'auth_group_permissions',
    'auth_user',
    'auth_user_groups',
    'auth_user_user_permissions',
    'django_admin_log',
    'django_session',
    'shop_category',
    'shop_product',
    'shop_cart',
    'shop_cartitem',
    'shop_order',
    'shop_orderitem',
]

print("Creating MongoDB collections...")
for collection_name in collections:
    if collection_name not in db.list_collection_names():
        db.create_collection(collection_name)
        print(f"  ✓ Created: {collection_name}")
    else:
        print(f"  - Exists: {collection_name}")

# Create indexes for shop models
print("\nCreating indexes...")

# Category indexes
db.shop_category.create_index('slug', unique=True)
print("  ✓ Category slug index")

# Product indexes
db.shop_product.create_index('slug', unique=True)
db.shop_product.create_index('available')
db.shop_product.create_index([('created_at', -1)])
print("  ✓ Product indexes")

# Cart indexes
db.shop_cart.create_index('user_id')
db.shop_cart.create_index('session_key')
print("  ✓ Cart indexes")

# CartItem indexes
db.shop_cartitem.create_index([('cart_id', 1), ('product_id', 1)], unique=True)
print("  ✓ CartItem indexes")

# Order indexes
db.shop_order.create_index('user_id')
db.shop_order.create_index([('created_at', -1)])
print("  ✓ Order indexes")

print("\n✅ MongoDB setup complete!")
print("\nNow you can:")
print("1. Create superuser: .\\venv\\Scripts\\python.exe .\\manage.py createsuperuser")
print("2. Populate data: .\\venv\\Scripts\\python.exe .\\populate_db.py")
print("3. Run server: .\\venv\\Scripts\\python.exe .\\manage.py runserver")
