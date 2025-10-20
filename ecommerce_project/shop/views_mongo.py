"""
Views using MongoDB for e-commerce data
"""
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.core.cache import cache
from .mongo_models import Category, Product, Cart, CartItem, Order, OrderItem


def get_or_create_cart(request):
    """Get or create cart for user or session"""
    if request.user.is_authenticated:
        cart, created = Cart.objects().get_or_create(
            user_id=request.user.id,
            defaults={}
        )
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        cart, created = Cart.objects().get_or_create(
            session_key=session_key,
            defaults={}
        )
    return cart


def product_list(request):
    """Display list of products with caching"""
    category_slug = request.GET.get('category')
    search_query = request.GET.get('q')

    # Create cache key
    cache_key = f"mongo_products_{category_slug}_{search_query}"

    # Try to get from cache
    context_data = cache.get(cache_key)

    if context_data is None:
        # Query MongoDB if not in cache
        products = Product.objects().filter(available=True)

        if category_slug:
            # Find category by slug
            try:
                category = Category.objects().get(slug=category_slug)
                products = [p for p in products if p.category_id == str(category._id)]
            except:
                products = []

        if search_query:
            # Simple search implementation
            products = [
                p for p in products
                if search_query.lower() in p.name.lower() or
                   search_query.lower() in p.description.lower()
            ]

        # Get all categories
        categories = Category.objects().all()

        context_data = {
            'products': products,
            'categories': categories,
        }

        # Cache for 5 minutes
        cache.set(cache_key, context_data, 300)

    cart = get_or_create_cart(request)
    context_data['cart_item_count'] = cart.get_item_count()

    return render(request, 'shop/product_list.html', context_data)


def product_detail(request, slug):
    """Display product details with caching"""
    cache_key = f"mongo_product_{slug}"
    product = cache.get(cache_key)

    if product is None:
        try:
            product = Product.objects().get(slug=slug)
            cache.set(cache_key, product, 300)
        except:
            messages.error(request, 'Product not found')
            return redirect('shop:product_list')

    cart = get_or_create_cart(request)

    context = {
        'product': product,
        'cart_item_count': cart.get_item_count(),
    }
    return render(request, 'shop/product_detail.html', context)


@require_POST
def add_to_cart(request, product_id):
    """Add product to cart"""
    try:
        product = Product.objects().get(_id=product_id)
    except:
        messages.error(request, 'Product not found')
        return redirect('shop:product_list')

    quantity = int(request.POST.get('quantity', 1))

    if not product.is_in_stock() or product.stock < quantity:
        messages.error(request, 'Product is out of stock')
        return redirect('shop:product_detail', slug=product.slug)

    cart = get_or_create_cart(request)

    # Check if item already exists
    existing_items = [item for item in cart.get_items() if item.product_id == product_id]

    if existing_items:
        cart_item = existing_items[0]
        cart_item.quantity += quantity
        cart_item.save()
    else:
        cart_item = CartItem(
            cart_id=str(cart._id),
            product_id=product_id,
            quantity=quantity
        )
        cart_item.save()

    messages.success(request, f'{product.name} added to cart')
    return redirect('shop:cart_detail')


def cart_detail(request):
    """Display cart"""
    cart = get_or_create_cart(request)
    cart_items = cart.get_items()

    context = {
        'cart': cart,
        'cart_items': cart_items,
        'cart_total': cart.get_total(),
        'cart_item_count': cart.get_item_count(),
    }
    return render(request, 'shop/cart_detail.html', context)


@require_POST
def update_cart(request, item_id):
    """Update cart item quantity"""
    try:
        cart_item = CartItem.objects().get(_id=item_id)
    except:
        messages.error(request, 'Cart item not found')
        return redirect('shop:cart_detail')

    quantity = int(request.POST.get('quantity', 1))

    if quantity > 0:
        product = cart_item.product
        if product and product.stock >= quantity:
            cart_item.quantity = quantity
            cart_item.save()
            messages.success(request, 'Cart updated')
        else:
            messages.error(request, 'Not enough stock')
    else:
        cart_item.delete()
        messages.success(request, 'Item removed from cart')

    return redirect('shop:cart_detail')


@require_POST
def remove_from_cart(request, item_id):
    """Remove item from cart"""
    try:
        cart_item = CartItem.objects().get(_id=item_id)
        cart_item.delete()
        messages.success(request, 'Item removed from cart')
    except:
        messages.error(request, 'Cart item not found')

    return redirect('shop:cart_detail')


def checkout(request):
    """Checkout page"""
    cart = get_or_create_cart(request)
    cart_items = cart.get_items()

    if not cart_items:
        messages.warning(request, 'Your cart is empty')
        return redirect('shop:product_list')

    context = {
        'cart': cart,
        'cart_items': cart_items,
        'cart_total': cart.get_total(),
    }
    return render(request, 'shop/checkout.html', context)


@require_POST
def place_order(request):
    """Place an order"""
    cart = get_or_create_cart(request)
    cart_items = cart.get_items()

    if not cart_items:
        messages.error(request, 'Your cart is empty')
        return redirect('shop:product_list')

    # Create order
    order = Order(
        user_id=request.user.id if request.user.is_authenticated else None,
        first_name=request.POST.get('first_name'),
        last_name=request.POST.get('last_name'),
        email=request.POST.get('email'),
        address=request.POST.get('address'),
        city=request.POST.get('city'),
        postal_code=request.POST.get('postal_code'),
        country=request.POST.get('country'),
        phone=request.POST.get('phone'),
        total_amount=cart.get_total()
    )
    order.save()

    # Create order items and update stock
    for cart_item in cart_items:
        product = cart_item.product

        OrderItem(
            order_id=str(order._id),
            product_id=str(product._id),
            product_name=product.name,
            price=product.price,
            quantity=cart_item.quantity
        ).save()

        # Update product stock
        product.stock -= cart_item.quantity
        product.save()

        # Invalidate product cache
        cache.delete(f"mongo_product_{product.slug}")

        # Delete cart item
        cart_item.delete()

    # Invalidate products cache
    cache.delete_pattern("mongo_products_*")

    messages.success(request, f'Order placed successfully! Order ID: {order.id}')
    return redirect('shop:order_confirmation', order_id=order.id)


def order_confirmation(request, order_id):
    """Order confirmation page"""
    try:
        order = Order.objects().get(_id=order_id)
    except:
        messages.error(request, 'Order not found')
        return redirect('shop:product_list')

    order_items = order.get_items()

    context = {
        'order': order,
        'order_items': order_items,
    }
    return render(request, 'shop/order_confirmation.html', context)


def order_list(request):
    """List user's orders"""
    if not request.user.is_authenticated:
        messages.warning(request, 'Please login to view orders')
        return redirect('shop:product_list')

    orders = Order.objects().filter(user_id=request.user.id)

    # Add items to each order
    for order in orders:
        order.items_list = order.get_items()

    context = {
        'orders': orders,
    }
    return render(request, 'shop/order_list.html', context)
