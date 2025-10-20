from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.core.cache import cache
from django.db.models import Q
from .models import Category, Product, Cart, CartItem, Order, OrderItem
import json


def get_or_create_cart(request):
    """Get or create cart for user or session"""
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        cart, created = Cart.objects.get_or_create(session_key=session_key)
    return cart


def product_list(request):
    """Display list of products with caching"""
    category_slug = request.GET.get('category')
    search_query = request.GET.get('q')

    # Create cache key
    cache_key = f"products_{category_slug}_{search_query}"

    # Try to get from cache
    products = cache.get(cache_key)

    if products is None:
        # Query database if not in cache
        products = Product.objects.filter(available=True)

        if category_slug:
            category = get_object_or_404(Category, slug=category_slug)
            products = products.filter(category=category)

        if search_query:
            products = products.filter(
                Q(name__icontains=search_query) |
                Q(description__icontains=search_query)
            )

        products = list(products.select_related('category'))

        # Cache for 5 minutes
        cache.set(cache_key, products, 300)

    # Get categories with caching
    categories = cache.get('all_categories')
    if categories is None:
        categories = list(Category.objects.all())
        cache.set('all_categories', categories, 600)

    cart = get_or_create_cart(request)

    context = {
        'products': products,
        'categories': categories,
        'cart_item_count': cart.get_item_count(),
    }
    return render(request, 'shop/product_list.html', context)


def product_detail(request, slug):
    """Display product details with caching"""
    cache_key = f"product_{slug}"
    product = cache.get(cache_key)

    if product is None:
        product = get_object_or_404(Product.objects.select_related('category'), slug=slug)
        cache.set(cache_key, product, 300)

    cart = get_or_create_cart(request)

    context = {
        'product': product,
        'cart_item_count': cart.get_item_count(),
    }
    return render(request, 'shop/product_detail.html', context)


@require_POST
def add_to_cart(request, product_id):
    """Add product to cart"""
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))

    if not product.is_in_stock() or product.stock < quantity:
        messages.error(request, 'Product is out of stock')
        return redirect('shop:product_detail', slug=product.slug)

    cart = get_or_create_cart(request)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)

    if not created:
        cart_item.quantity += quantity
    else:
        cart_item.quantity = quantity

    cart_item.save()
    messages.success(request, f'{product.name} added to cart')

    return redirect('shop:cart_detail')


def cart_detail(request):
    """Display cart"""
    cart = get_or_create_cart(request)
    cart_items = cart.items.select_related('product')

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
    cart_item = get_object_or_404(CartItem, id=item_id)
    quantity = int(request.POST.get('quantity', 1))

    if quantity > 0:
        if cart_item.product.stock >= quantity:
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
    cart_item = get_object_or_404(CartItem, id=item_id)
    cart_item.delete()
    messages.success(request, 'Item removed from cart')
    return redirect('shop:cart_detail')


def checkout(request):
    """Checkout page"""
    cart = get_or_create_cart(request)
    cart_items = cart.items.select_related('product')

    if not cart_items.exists():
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
    cart_items = cart.items.select_related('product')

    if not cart_items.exists():
        messages.error(request, 'Your cart is empty')
        return redirect('shop:product_list')

    # Create order
    order = Order.objects.create(
        user=request.user if request.user.is_authenticated else None,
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

    # Create order items and update stock
    for cart_item in cart_items:
        OrderItem.objects.create(
            order=order,
            product=cart_item.product,
            price=cart_item.product.price,
            quantity=cart_item.quantity
        )

        # Update product stock
        product = cart_item.product
        product.stock -= cart_item.quantity
        product.save()

        # Invalidate product cache
        cache.delete(f"product_{product.slug}")

    # Clear cart
    cart_items.delete()

    # Invalidate products cache
    cache.delete_pattern("products_*")

    messages.success(request, f'Order placed successfully! Order ID: {order.id}')
    return redirect('shop:order_confirmation', order_id=order.id)


def order_confirmation(request, order_id):
    """Order confirmation page"""
    order = get_object_or_404(Order, id=order_id)
    order_items = order.items.select_related('product')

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

    orders = Order.objects.filter(user=request.user).prefetch_related('items__product')

    context = {
        'orders': orders,
    }
    return render(request, 'shop/order_list.html', context)
