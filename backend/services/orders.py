
from datetime import datetime, timedelta
from uuid import uuid4

from services.cart import get_cart, clear_cart

orders = {}
confirmations = {}




def preview_order(user_id, dishes):
    cart = get_cart(user_id, dishes)

    if not cart["items"]:
        raise ValueError("Your cart is empty")

    confirmation_id = "CONF-" + str(uuid4())[:8].upper()

    confirmations[confirmation_id] = {
        "user_id": user_id,
        "cart": cart,
        "expires_at": datetime.now() + timedelta(minutes=5),
        "used": False,
        "high_value_confirmed": cart["total_price"] <= 2000
    }

    if cart["total_price"] > 2000:
        return {
            "confirmation_id": confirmation_id,
            "requires_confirmation": True,
            "message": "Your order exceeds Rs. 2000. Please confirm if you want to proceed.",
            "items": cart["items"],
            "total_price": cart["total_price"]
        }

    return {
        "confirmation_id": confirmation_id,
        "requires_confirmation": False,
        "message": "Please review your order and confirm before placing it.",
        "items": cart["items"],
        "total_price": cart["total_price"],
        "expires_in_minutes": 5
    }

def confirm_high_value_order(user_id, confirmation_id):
    confirmation = confirmations.get(confirmation_id)

    if not confirmation:
        raise ValueError("Invalid confirmation ID")

    if confirmation["user_id"] != user_id:
        raise ValueError("This confirmation belongs to another user")

    if confirmation["used"]:
        raise ValueError("This confirmation has already been used")

    if datetime.now() > confirmation["expires_at"]:
        raise ValueError("Confirmation has expired. Preview your order again.")

    if confirmation["cart"]["total_price"] <= 2000:
        raise ValueError("Second confirmation is not required")

    confirmation["high_value_confirmed"] = True

    return {
        "message": "Second confirmation received. You can now place your order.",
        "confirmation_id": confirmation_id
    }


def place_order(user_id, confirmation_id, dishes):
    confirmation = confirmations.get(confirmation_id)

    if not confirmation:
        raise ValueError("Invalid confirmation ID")

    if confirmation["user_id"] != user_id:
        raise ValueError("This confirmation belongs to another user")

    if confirmation["used"]:
        raise ValueError("This confirmation has already been used")

    if datetime.now() > confirmation["expires_at"]:
        raise ValueError("Confirmation has expired. Preview your order again.")

    current_cart = get_cart(user_id, dishes)

    if current_cart != confirmation["cart"]:
        raise ValueError("Cart changed. Please preview your order again.")

    if not current_cart["items"]:
        raise ValueError("Your cart is empty")

    if current_cart["total_price"] > 2000 and not confirmation["high_value_confirmed"]:
        raise ValueError("Second confirmation is required for orders above Rs. 2000")

    order_id = "ORD-" + str(uuid4())[:8].upper()

    order = {
        "order_id": order_id,
        "user_id": user_id,
        "items": current_cart["items"],
        "total_price": current_cart["total_price"],
        "status": "PLACED",
        "created_at": datetime.now().isoformat()
    }

    orders[order_id] = order
    confirmation["used"] = True
    clear_cart(user_id)

    return order


def track_order(order_id):
    if order_id not in orders:
        raise ValueError("Order not found")

    order = orders[order_id]

    if order["status"] == "CANCELLED":
        return order

    status_flow = [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED"
    ]

    current_status = order["status"]

    if current_status not in status_flow:
        raise ValueError("Invalid order status")

    current_index = status_flow.index(current_status)

    if current_index < len(status_flow) - 1:
        order["status"] = status_flow[current_index + 1]

    return order
def cancel_order(order_id, user_id):
    if order_id not in orders:
        raise ValueError("Order not found")

    order = orders[order_id]

    if order["user_id"] != user_id:
        raise ValueError("You cannot cancel another user's order")

    if order["status"] != "PLACED":
        raise ValueError("Only PLACED orders can be cancelled")

    order["status"] = "CANCELLED"

    return order