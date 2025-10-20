"""
MongoDB connection and utilities for e-commerce data
"""
import pymongo
from django.conf import settings
from bson import ObjectId


class MongoDB:
    """MongoDB connection manager"""
    _client = None
    _db = None

    @classmethod
    def get_client(cls):
        """Get or create MongoDB client"""
        if cls._client is None:
            config = settings.MONGODB_DATABASES
            host = config.get('host', 'localhost')
            port = config.get('port', 27017)

            # Build connection string
            if 'username' in config and 'password' in config:
                username = config['username']
                password = config['password']
                auth_source = config.get('authSource', 'admin')
                connection_string = f"mongodb://{username}:{password}@{host}:{port}/{auth_source}"
            else:
                connection_string = f"mongodb://{host}:{port}/"

            cls._client = pymongo.MongoClient(connection_string)

        return cls._client

    @classmethod
    def get_db(cls):
        """Get MongoDB database"""
        if cls._db is None:
            client = cls.get_client()
            db_name = settings.MONGODB_DATABASES.get('name', 'ecommerce_db')
            cls._db = client[db_name]

        return cls._db

    @classmethod
    def get_collection(cls, name):
        """Get a specific collection"""
        db = cls.get_db()
        return db[name]


# Collection names
COLLECTIONS = {
    'categories': 'shop_categories',
    'products': 'shop_products',
    'carts': 'shop_carts',
    'cart_items': 'shop_cart_items',
    'orders': 'shop_orders',
    'order_items': 'shop_order_items',
}


def get_collection(name):
    """Shortcut to get a collection"""
    collection_name = COLLECTIONS.get(name, name)
    return MongoDB.get_collection(collection_name)
