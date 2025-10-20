from django.urls import path
from . import views_mongo as views  # Use MongoDB views

app_name = 'shop'

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<str:product_id>/', views.add_to_cart, name='add_to_cart'),  # Changed to str for MongoDB ObjectId
    path('cart/update/<str:item_id>/', views.update_cart, name='update_cart'),  # Changed to str
    path('cart/remove/<str:item_id>/', views.remove_from_cart, name='remove_from_cart'),  # Changed to str
    path('checkout/', views.checkout, name='checkout'),
    path('order/place/', views.place_order, name='place_order'),
    path('order/<str:order_id>/confirmation/', views.order_confirmation, name='order_confirmation'),  # Changed to str
    path('orders/', views.order_list, name='order_list'),
]
