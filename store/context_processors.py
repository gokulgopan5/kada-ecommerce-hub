
from .models import Cart


def cart_item_count(request):

    session_key = request.session.session_key

    if not session_key:
        return {'cart_item_count': 0}

    cart = Cart.objects.filter(
        session_key=session_key
    ).first()

    if not cart:
        return {'cart_item_count': 0}

    total_items = sum(
        item.quantity for item in cart.items.all()
    )

    return {
        'cart_item_count': total_items
    }
