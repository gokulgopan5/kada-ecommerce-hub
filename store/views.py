
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db import transaction
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.shortcuts import get_object_or_404, redirect
from .models import Order, ProductVariant, ProductSize
from django.db.models import Q
from .models import (
    Product,
    Category,
    ProductVariant,
    ProductSize,
    Cart,
    CartItem,
    Order,
    OrderItem,
)


# ==========================================
# HOME PAGE
# ==========================================

def home(request):
    products = Product.objects.filter(
        is_active=True
    ).select_related('category')

    categories = Category.objects.filter(is_active=True)

    search_query = request.GET.get('q', '').strip()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    context = {
        'products': products,
        'categories': categories,
        'search_query': search_query,
    }

    return render(request, 'store/home.html', context)
# ==========================================
# CATEGORY PAGE
# ==========================================

def category_detail(request, category_id):
    category = get_object_or_404(
        Category,
        id=category_id,
        is_active=True
    )

    products = Product.objects.filter(
        category=category,
        is_active=True,
        stock_quantity__gt=0
    )

    context = {
        'category': category,
        'products': products,
    }

    return render(request, 'store/category_detail.html', context)


# ==========================================
# PRODUCT DETAIL PAGE
# ==========================================

def product_detail(request, product_id):
    product = get_object_or_404(
        Product,
        id=product_id,
        is_active=True
    )

    variants = ProductVariant.objects.filter(
        product=product,
        is_active=True
    ).prefetch_related('images', 'sizes')

    context = {
        'product': product,
        'variants': variants,
    }

    return render(
        request,
        'store/product_detail.html',
        context
    )


# ==========================================
# ADD TO CART
# ==========================================

@require_POST
@transaction.atomic
def add_to_cart(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id,
        is_active=True
    )

    variant_id = request.POST.get('variant_id')
    selected_size = request.POST.get('size', '').strip().upper()

    if not variant_id:
        messages.error(request, 'Please select a colour.')
        return redirect('product_detail', product_id=product.id)

    variant = get_object_or_404(
        ProductVariant.objects.select_for_update(),
        id=variant_id,
        product=product,
        is_active=True
    )

    # Determine whether this product requires a size
    requires_size = product.category.name.strip().lower() == 'apparel'

    if requires_size:
        valid_sizes = dict(ProductSize.SIZE_CHOICES)

        if selected_size not in valid_sizes:
            messages.error(request, 'Please select a valid size.')
            return redirect('product_detail', product_id=product.id)

        size_record = ProductSize.objects.select_for_update().filter(
            variant=variant,
            size=selected_size
        ).first()

        if not size_record or size_record.stock_quantity <= 0:
            messages.error(request, 'This size is currently out of stock.')
            return redirect('product_detail', product_id=product.id)

        available_stock = size_record.stock_quantity

    else:
        selected_size = ''

        if variant.stock_quantity <= 0:
            messages.error(request, 'This colour is currently out of stock.')
            return redirect('product_detail', product_id=product.id)

        available_stock = variant.stock_quantity

    # Create or retrieve the visitor's session
    if not request.session.session_key:
        request.session.create()

    cart, created = Cart.objects.get_or_create(
        session_key=request.session.session_key
    )

    # Check whether this exact variant and size are already in the cart
    cart_item = CartItem.objects.filter(
        cart=cart,
        variant=variant,
        size=selected_size
    ).first()

    if cart_item:

        if cart_item.quantity + 1 > available_stock:
            messages.error(
                request,
                'You cannot add more than the available stock.'
            )
            return redirect('product_detail', product_id=product.id)

        cart_item.quantity += 1
        cart_item.save(update_fields=['quantity'])

    else:

        CartItem.objects.create(
            cart=cart,
            variant=variant,
            size=selected_size,
            quantity=1,
            price_at_add=product.price
        )

    messages.success(
        request,
        f'{product.name} has been added to your bag.'
    )

    return redirect('product_detail', product_id=product.id)

# ==========================================
# SHOPPING BAG PAGE
# ==========================================

def cart_detail(request):

    cart = None
    cart_items = []
    cart_total = 0

    if request.session.session_key:
        cart = Cart.objects.filter(
            session_key=request.session.session_key
        ).first()

    if cart:
        cart_items = cart.items.select_related(
            'variant__product'
        ).prefetch_related(
            'variant__images'
        )

        for item in cart_items:
            cart_total += item.subtotal

    context = {
        'cart': cart,
        'cart_items': cart_items,
        'cart_total': cart_total,
    }

    return render(
        request,
        'store/cart.html',
        context
    )

# ==========================================
# REMOVE ITEM FROM CART
# ==========================================

@require_POST
def remove_from_cart(request, item_id):

    if not request.session.session_key:
        return redirect('cart_detail')

    cart = Cart.objects.filter(
        session_key=request.session.session_key
    ).first()

    if cart:
        CartItem.objects.filter(
            id=item_id,
            cart=cart
        ).delete()

        messages.success(
            request,
            'Item removed from your shopping bag.'
        )

    return redirect('cart_detail')


# ==========================================
# UPDATE CART ITEM QUANTITY
# ==========================================

@require_POST
@transaction.atomic
def update_cart_quantity(request, item_id):

    if not request.session.session_key:
        return redirect('cart_detail')

    cart = Cart.objects.filter(
        session_key=request.session.session_key
    ).first()

    if not cart:
        return redirect('cart_detail')

    item = get_object_or_404(
        CartItem.objects.select_for_update(),
        id=item_id,
        cart=cart
    )

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        messages.error(request, 'Invalid quantity.')
        return redirect('cart_detail')

    if quantity <= 0:
        item.delete()
        messages.success(request, 'Item removed from your bag.')
        return redirect('cart_detail')

    product = item.variant.product

    if product.category.name.strip().lower() == 'apparel':
        size_record = ProductSize.objects.filter(
            variant=item.variant,
            size=item.size
        ).first()

        available_stock = (
            size_record.stock_quantity if size_record else 0
        )
    else:
        available_stock = item.variant.stock_quantity

    if quantity > available_stock:
        messages.error(
            request,
            f'Only {available_stock} pieces are available.'
        )
        return redirect('cart_detail')

    item.quantity = quantity
    item.save(update_fields=['quantity'])

    messages.success(request, 'Bag quantity updated.')

    return redirect('cart_detail')
def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'store/login.html')


def user_logout(request):
    logout(request)
    return redirect('home')
def user_register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return redirect('register')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('register')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')
            return redirect('register')

        User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        messages.success(request, 'Account created successfully. Please login.')
        return redirect('login')

    return render(request, 'store/register.html')



@transaction.atomic
def checkout(request):

    # Get current session
    session_key = request.session.session_key

    if not session_key:
        messages.error(request, 'Your shopping bag is empty.')
        return redirect('cart_detail')

    cart = Cart.objects.filter(
        session_key=session_key
    ).first()

    if not cart or not cart.items.exists():
        messages.error(request, 'Your shopping bag is empty.')
        return redirect('cart_detail')

    # Process order submission
    if request.method == 'POST':

        # Collect customer details
        customer_name = request.POST.get('customer_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()

        address_line_1 = request.POST.get('address_line_1', '').strip()
        address_line_2 = request.POST.get('address_line_2', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', '').strip()
        postal_code = request.POST.get('postal_code', '').strip()
        landmark = request.POST.get('landmark', '').strip()

        payment_method = request.POST.get('payment_method')

        # Validate required fields
        if not all([
            customer_name,
            email,
            phone,
            address_line_1,
            city,
            state,
            postal_code
        ]):
            messages.error(request, 'Please fill in all required details.')
            return redirect('checkout')

        # Validate email
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, 'Please enter a valid email address.')
            return redirect('checkout')

        # Validate phone number
        phone_digits = ''.join(
            character for character in phone if character.isdigit()
        )

        if len(phone_digits) < 10 or len(phone_digits) > 15:
            messages.error(request, 'Please enter a valid phone number.')
            return redirect('checkout')

        # Validate Indian PIN code
        if not postal_code.isdigit() or len(postal_code) != 6:
            messages.error(request, 'Please enter a valid 6-digit PIN code.')
            return redirect('checkout')

        # COD is currently supported
        if payment_method != 'COD':
            messages.error(
                request,
                'Online payment is not available yet. Please select Cash on Delivery.'
            )
            return redirect('checkout')

        # Get cart items
        cart_items = list(
            cart.items.select_related(
                'variant__product__category'
            )
        )

        if not cart_items:
            messages.error(request, 'Your shopping bag is empty.')
            return redirect('cart_detail')

        stock_records = []

        # Check stock before creating the order
        for item in cart_items:

            try:
                variant = ProductVariant.objects.select_for_update().select_related(
                    'product__category'
                ).get(pk=item.variant_id)
            except ProductVariant.DoesNotExist:
                messages.error(
                    request,
                    'A product in your bag is no longer available.'
                )
                return redirect('cart_detail')

            product = variant.product

            if not product.is_active or not variant.is_active:
                messages.error(
                    request,
                    f'{product.name} is currently unavailable.'
                )
                return redirect('cart_detail')

            if item.quantity <= 0:
                messages.error(request, 'Invalid product quantity.')
                return redirect('cart_detail')

            if product.category.name.strip().lower() == 'apparel':

                size_stock = ProductSize.objects.select_for_update().filter(
                    variant=variant,
                    size=item.size
                ).first()

                if not size_stock or size_stock.stock_quantity < item.quantity:
                    messages.error(
                        request,
                        f'Insufficient stock for {product.name}, size {item.size}.'
                    )
                    return redirect('cart_detail')

                stock_records.append(size_stock)

            else:

                if variant.stock_quantity < item.quantity:
                    messages.error(
                        request,
                        f'Insufficient stock for {product.name}.'
                    )
                    return redirect('cart_detail')

                stock_records.append(variant)

        # Calculate total using server-side cart prices
        subtotal = sum(
            (
                item.price_at_add * item.quantity
                for item in cart_items
            ),
            Decimal('0.00')
        )

        shipping_charge = Decimal('0.00')
        total_amount = subtotal + shipping_charge

        # Create order
        order = Order.objects.create(
            user=(
                request.user
                if request.user.is_authenticated
                else None
            ),
            customer_name=customer_name,
            email=email,
            phone=phone,
            address_line_1=address_line_1,
            address_line_2=address_line_2,
            city=city,
            state=state,
            postal_code=postal_code,
            landmark=landmark,
            subtotal=subtotal,
            shipping_charge=shipping_charge,
            total_amount=total_amount,
            payment_method='COD',
            payment_status='PENDING',
        )

        # Create order items and update stock
        for item, stock_record in zip(cart_items, stock_records):

            item_subtotal = item.price_at_add * item.quantity

            OrderItem.objects.create(
                order=order,
                product=item.variant.product,
                product_name=item.variant.product.name,
                color_name=item.variant.color_name,
                size=item.size,
                quantity=item.quantity,
                unit_price=item.price_at_add,
                subtotal=item_subtotal,
            )

            stock_record.stock_quantity -= item.quantity

            stock_record.save(
                update_fields=['stock_quantity']
            )

        # Clear shopping bag after successful order
        cart.items.all().delete()

        # Show order confirmation
        return render(
            request,
            'store/order_success.html',
            {'order': order}
        )

    # Display checkout page
    cart_items = cart.items.select_related(
        'variant__product'
    ).prefetch_related(
        'variant__images'
    )

    cart_total = sum(
        (
            item.price_at_add * item.quantity
            for item in cart_items
        ),
        Decimal('0.00')
    )

    return render(
        request,
        'store/checkout.html',
        {
            'cart_items': cart_items,
            'cart_total': cart_total,
        }
    )
@login_required
def my_orders(request):
    orders = Order.objects.filter(
    user=request.user
).prefetch_related('items').order_by('-created_at')

    return render(request, 'store/my_orders.html', {
        'orders': orders
    })   
@login_required
def my_account(request):
    return render(request, 'store/my_account.html', {
        'customer': request.user
    })
@login_required
@require_POST
@transaction.atomic
def cancel_order(request, order_id):
    order = get_object_or_404(
        Order.objects.select_for_update(),
        id=order_id,
        user=request.user
    )

    if order.order_status not in ['PENDING', 'CONFIRMED']:
        messages.error(request, "This order cannot be cancelled.")
        return redirect('my_orders')

    for item in order.items.all():
        if item.product:
            variant = ProductVariant.objects.filter(
                product=item.product,
                color_name=item.color_name
            ).first()

            if variant:
                variant.stock_quantity += item.quantity
                variant.save(update_fields=['stock_quantity'])

                size = ProductSize.objects.filter(
                    variant=variant,
                    size=item.size
                ).first()

                if size:
                    size.stock_quantity += item.quantity
                    size.save(update_fields=['stock_quantity'])

    order.order_status = 'CANCELLED'
    order.save(update_fields=['order_status', 'updated_at'])

    messages.success(request, "Your order has been cancelled successfully.")
    return redirect('my_orders')