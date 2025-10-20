"""
Sample data population script for the e-commerce database
Run this after migrations: python populate_db.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce_site.settings')
django.setup()

from shop.models import Category, Product
from django.utils.text import slugify


def populate_database():
    print("Populating database with sample data...")

    # Create Categories
    categories_data = [
        {
            'name': 'Electronics',
            'description': 'Electronic devices and accessories'
        },
        {
            'name': 'Clothing',
            'description': 'Fashion and apparel'
        },
        {
            'name': 'Books',
            'description': 'Books and educational materials'
        },
        {
            'name': 'Home & Garden',
            'description': 'Home improvement and garden supplies'
        },
        {
            'name': 'Sports',
            'description': 'Sports equipment and accessories'
        },
    ]

    categories = {}
    for cat_data in categories_data:
        category, created = Category.objects.get_or_create(
            name=cat_data['name'],
            defaults={
                'slug': slugify(cat_data['name']),
                'description': cat_data['description']
            }
        )
        categories[cat_data['name']] = category
        status = "Created" if created else "Already exists"
        print(f"  {status}: Category '{category.name}'")

    # Create Products
    products_data = [
        # Electronics
        {
            'category': 'Electronics',
            'name': 'Wireless Bluetooth Headphones',
            'description': 'Premium noise-canceling wireless headphones with 30-hour battery life and superior sound quality.',
            'price': 149.99,
            'stock': 50,
        },
        {
            'category': 'Electronics',
            'name': 'Smart Watch Series 5',
            'description': 'Advanced fitness tracking, heart rate monitoring, GPS, and smartphone notifications.',
            'price': 299.99,
            'stock': 35,
        },
        {
            'category': 'Electronics',
            'name': 'Wireless Charging Pad',
            'description': 'Fast wireless charger compatible with all Qi-enabled devices.',
            'price': 29.99,
            'stock': 100,
        },
        {
            'category': 'Electronics',
            'name': '4K Action Camera',
            'description': 'Waterproof 4K action camera with image stabilization and WiFi connectivity.',
            'price': 199.99,
            'stock': 25,
        },

        # Clothing
        {
            'category': 'Clothing',
            'name': 'Classic Cotton T-Shirt',
            'description': 'Comfortable 100% cotton t-shirt available in multiple colors. Perfect for everyday wear.',
            'price': 19.99,
            'stock': 200,
        },
        {
            'category': 'Clothing',
            'name': 'Slim Fit Jeans',
            'description': 'Modern slim fit jeans with stretch fabric for maximum comfort.',
            'price': 59.99,
            'stock': 75,
        },
        {
            'category': 'Clothing',
            'name': 'Winter Jacket',
            'description': 'Warm insulated winter jacket with water-resistant outer shell.',
            'price': 129.99,
            'stock': 40,
        },
        {
            'category': 'Clothing',
            'name': 'Running Shoes',
            'description': 'Lightweight running shoes with cushioned sole and breathable mesh.',
            'price': 89.99,
            'stock': 60,
        },

        # Books
        {
            'category': 'Books',
            'name': 'Python Programming for Beginners',
            'description': 'Complete guide to learning Python programming from scratch with practical examples.',
            'price': 34.99,
            'stock': 80,
        },
        {
            'category': 'Books',
            'name': 'Web Development Masterclass',
            'description': 'Comprehensive web development course covering HTML, CSS, JavaScript, and modern frameworks.',
            'price': 44.99,
            'stock': 65,
        },
        {
            'category': 'Books',
            'name': 'Data Science Handbook',
            'description': 'Essential guide to data science, machine learning, and statistical analysis.',
            'price': 49.99,
            'stock': 55,
        },

        # Home & Garden
        {
            'category': 'Home & Garden',
            'name': 'Robot Vacuum Cleaner',
            'description': 'Smart robot vacuum with automatic scheduling and multiple cleaning modes.',
            'price': 249.99,
            'stock': 30,
        },
        {
            'category': 'Home & Garden',
            'name': 'LED Desk Lamp',
            'description': 'Adjustable LED desk lamp with multiple brightness levels and USB charging port.',
            'price': 39.99,
            'stock': 90,
        },
        {
            'category': 'Home & Garden',
            'name': 'Garden Tool Set',
            'description': 'Complete 10-piece garden tool set with carrying case.',
            'price': 69.99,
            'stock': 45,
        },

        # Sports
        {
            'category': 'Sports',
            'name': 'Yoga Mat Premium',
            'description': 'Extra thick yoga mat with non-slip surface and carrying strap.',
            'price': 34.99,
            'stock': 100,
        },
        {
            'category': 'Sports',
            'name': 'Adjustable Dumbbells Set',
            'description': 'Space-saving adjustable dumbbells from 5-52.5 lbs with quick-change weight system.',
            'price': 299.99,
            'stock': 20,
        },
        {
            'category': 'Sports',
            'name': 'Camping Tent 4-Person',
            'description': 'Waterproof 4-person camping tent with easy setup and ventilation system.',
            'price': 159.99,
            'stock': 35,
        },
        {
            'category': 'Sports',
            'name': 'Mountain Bike Helmet',
            'description': 'Lightweight protective helmet with adjustable fit and ventilation.',
            'price': 54.99,
            'stock': 70,
        },
    ]

    for prod_data in products_data:
        category = categories[prod_data['category']]
        product, created = Product.objects.get_or_create(
            name=prod_data['name'],
            defaults={
                'category': category,
                'slug': slugify(prod_data['name']),
                'description': prod_data['description'],
                'price': prod_data['price'],
                'stock': prod_data['stock'],
                'available': True,
            }
        )
        status = "Created" if created else "Already exists"
        print(f"  {status}: Product '{product.name}' - ${product.price}")

    print("\n✓ Database populated successfully!")
    print(f"  Total Categories: {Category.objects.count()}")
    print(f"  Total Products: {Product.objects.count()}")


if __name__ == '__main__':
    populate_database()
