
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path(
        'category/<int:category_id>/',
        views.category_detail,
        name='category_detail'
    ),

    path(
        'product/<int:product_id>/',
        views.product_detail,
        name='product_detail'
    ),

    path(
        'cart/add/<int:product_id>/',
        views.add_to_cart,
        name='add_to_cart'
    ),

    path(
        'cart/',
        views.cart_detail,
        name='cart_detail'
    ),
    path(
    'cart/remove/<int:item_id>/',
    views.remove_from_cart,
    name='remove_from_cart'
),
    path(
    'cart/update/<int:item_id>/',
    views.update_cart_quantity,
    name='update_cart_quantity'
),
    path('login/', views.user_login, name='login'),
    path('register/', views.user_register, name='register'),
path('logout/', views.user_logout, name='logout'),
path('checkout/', views.checkout, name='checkout'),
path('my-orders/', views.my_orders, name='my_orders'),
path('my-orders/cancel/<int:order_id>/', views.cancel_order, name='cancel_order'),
path('my-account/', views.my_account, name='my_account'),
]
