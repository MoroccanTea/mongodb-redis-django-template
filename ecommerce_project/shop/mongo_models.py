"""
MongoDB-based models for e-commerce data
This provides an interface similar to Django ORM but stores data in MongoDB
"""
from datetime import datetime
from bson import ObjectId
from .mongodb import get_collection
from decimal import Decimal


class MongoBaseModel:
    """Base class for MongoDB models"""
    collection_name = None

    def __init__(self, **kwargs):
        self._id = kwargs.get('_id')
        for key, value in kwargs.items():
            setattr(self, key, value)

    @classmethod
    def get_collection(cls):
        return get_collection(cls.collection_name)

    @classmethod
    def objects(cls):
        """Return a query manager"""
        return MongoQueryManager(cls)

    def save(self):
        """Save the model to MongoDB"""
        data = self.to_dict()
        collection = self.get_collection()

        if self._id:
            # Update existing
            collection.update_one({'_id': ObjectId(self._id)}, {'$set': data})
        else:
            # Insert new
            result = collection.insert_one(data)
            self._id = str(result.inserted_id)

        return self

    def delete(self):
        """Delete the model from MongoDB"""
        if self._id:
            collection = self.get_collection()
            collection.delete_one({'_id': ObjectId(self._id)})

    def to_dict(self):
        """Convert model to dictionary"""
        data = {}
        for key, value in self.__dict__.items():
            if not key.startswith('_'):
                data[key] = value
        return data

    @property
    def id(self):
        """Get string ID"""
        return str(self._id) if self._id else None


class MongoQueryManager:
    """Query manager for MongoDB models"""
    def __init__(self, model_class):
        self.model_class = model_class
        self.collection = model_class.get_collection()

    def all(self):
        """Get all documents"""
        docs = self.collection.find()
        return [self.model_class(**doc) for doc in docs]

    def filter(self, **kwargs):
        """Filter documents"""
        docs = self.collection.find(kwargs)
        return [self.model_class(**doc) for doc in docs]

    def get(self, **kwargs):
        """Get a single document"""
        if '_id' in kwargs:
            kwargs['_id'] = ObjectId(kwargs['_id'])
        doc = self.collection.find_one(kwargs)
        if doc:
            return self.model_class(**doc)
        raise Exception(f"{self.model_class.__name__} not found")

    def get_or_create(self, defaults=None, **kwargs):
        """Get or create a document"""
        try:
            obj = self.get(**kwargs)
            return obj, False
        except:
            if defaults:
                kwargs.update(defaults)
            obj = self.model_class(**kwargs)
            obj.save()
            return obj, True

    def count(self):
        """Count documents"""
        return self.collection.count_documents({})

    def delete(self):
        """Delete multiple documents"""
        self.collection.delete_many({})


class Category(MongoBaseModel):
    """Category model - stored in MongoDB"""
    collection_name = 'categories'

    def __init__(self, **kwargs):
        self.name = kwargs.get('name', '')
        self.slug = kwargs.get('slug', '')
        self.description = kwargs.get('description', '')
        self.created_at = kwargs.get('created_at', datetime.now())
        self.updated_at = kwargs.get('updated_at', datetime.now())
        super().__init__(**kwargs)

    def __str__(self):
        return self.name


class Product(MongoBaseModel):
    """Product model - stored in MongoDB"""
    collection_name = 'products'

    def __init__(self, **kwargs):
        self.category_id = kwargs.get('category_id')
        self.name = kwargs.get('name', '')
        self.slug = kwargs.get('slug', '')
        self.description = kwargs.get('description', '')
        self.price = float(kwargs.get('price', 0))
        self.stock = int(kwargs.get('stock', 0))
        self.available = kwargs.get('available', True)
        self.image_url = kwargs.get('image_url', '')
        self.created_at = kwargs.get('created_at', datetime.now())
        self.updated_at = kwargs.get('updated_at', datetime.now())
        super().__init__(**kwargs)

    def __str__(self):
        return self.name

    def is_in_stock(self):
        return self.stock > 0

    @property
    def category(self):
        """Get the category object"""
        if self.category_id:
            return Category.objects().get(_id=self.category_id)
        return None


class Cart(MongoBaseModel):
    """Shopping cart - stored in MongoDB"""
    collection_name = 'carts'

    def __init__(self, **kwargs):
        self.user_id = kwargs.get('user_id')
        self.session_key = kwargs.get('session_key')
        self.created_at = kwargs.get('created_at', datetime.now())
        self.updated_at = kwargs.get('updated_at', datetime.now())
        super().__init__(**kwargs)

    def get_items(self):
        """Get all cart items"""
        return CartItem.objects().filter(cart_id=str(self._id))

    def get_total(self):
        """Calculate cart total"""
        items = self.get_items()
        total = sum(item.get_subtotal() for item in items)
        return total

    def get_item_count(self):
        """Count items in cart"""
        items = self.get_items()
        return sum(item.quantity for item in items)


class CartItem(MongoBaseModel):
    """Cart item - stored in MongoDB"""
    collection_name = 'cart_items'

    def __init__(self, **kwargs):
        self.cart_id = kwargs.get('cart_id')
        self.product_id = kwargs.get('product_id')
        self.quantity = int(kwargs.get('quantity', 1))
        self.created_at = kwargs.get('created_at', datetime.now())
        self.updated_at = kwargs.get('updated_at', datetime.now())
        super().__init__(**kwargs)

    @property
    def product(self):
        """Get the product object"""
        if self.product_id:
            return Product.objects().get(_id=self.product_id)
        return None

    @property
    def cart(self):
        """Get the cart object"""
        if self.cart_id:
            return Cart.objects().get(_id=self.cart_id)
        return None

    def get_subtotal(self):
        """Calculate subtotal"""
        product = self.product
        if product:
            return product.price * self.quantity
        return 0


class Order(MongoBaseModel):
    """Order - stored in MongoDB"""
    collection_name = 'orders'

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    def __init__(self, **kwargs):
        self.user_id = kwargs.get('user_id')
        self.first_name = kwargs.get('first_name', '')
        self.last_name = kwargs.get('last_name', '')
        self.email = kwargs.get('email', '')
        self.address = kwargs.get('address', '')
        self.city = kwargs.get('city', '')
        self.postal_code = kwargs.get('postal_code', '')
        self.country = kwargs.get('country', '')
        self.phone = kwargs.get('phone', '')
        self.status = kwargs.get('status', 'pending')
        self.total_amount = float(kwargs.get('total_amount', 0))
        self.created_at = kwargs.get('created_at', datetime.now())
        self.updated_at = kwargs.get('updated_at', datetime.now())
        super().__init__(**kwargs)

    def get_items(self):
        """Get all order items"""
        return OrderItem.objects().filter(order_id=str(self._id))

    def get_status_display(self):
        """Get human-readable status"""
        for code, display in self.STATUS_CHOICES:
            if code == self.status:
                return display
        return self.status


class OrderItem(MongoBaseModel):
    """Order item - stored in MongoDB"""
    collection_name = 'order_items'

    def __init__(self, **kwargs):
        self.order_id = kwargs.get('order_id')
        self.product_id = kwargs.get('product_id')
        self.product_name = kwargs.get('product_name', '')  # Store product name in case product is deleted
        self.price = float(kwargs.get('price', 0))
        self.quantity = int(kwargs.get('quantity', 1))
        super().__init__(**kwargs)

    @property
    def product(self):
        """Get the product object"""
        if self.product_id:
            try:
                return Product.objects().get(_id=self.product_id)
            except:
                return None
        return None

    @property
    def order(self):
        """Get the order object"""
        if self.order_id:
            return Order.objects().get(_id=self.order_id)
        return None

    def get_subtotal(self):
        """Calculate subtotal"""
        return self.price * self.quantity
