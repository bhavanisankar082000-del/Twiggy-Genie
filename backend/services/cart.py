
import sqlite3
from pathlib import Path

from services.catalog import filter_dishes, is_restaurant_open

# Use the same database file as user authentication
DB_PATH = Path(__file__).resolve().parent.parent / "twiggy_users.db"


def get_connection():
    return sqlite3.connect(DB_PATH, timeout=30)


def initialize_cart_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cart_items (
                user_id TEXT NOT NULL,
                dish_id TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity >= 1),
                PRIMARY KEY (user_id, dish_id)
            )
        """)


initialize_cart_database()


def get_price(dish):
    try:
        return float(dish.get("price") or 0)
    except (ValueError, TypeError):
        return 0.0


def add_to_cart(
    user_id,
    dish_id,
    quantity,
    dishes,
    restaurants,
    diet,
    allergens
):
    if quantity < 1:
        raise ValueError("Quantity must be at least 1")

    dish_id = str(dish_id)

    dish = next(
        (d for d in dishes if str(d.get("id")) == dish_id),
        None
    )

    if dish is None:
        raise ValueError("Dish not found")

    restaurant = next(
        (
            r for r in restaurants
            if str(r.get("id")) == str(dish.get("restaurant_id"))
        ),
        None
    )

    if restaurant is None:
        raise ValueError("Restaurant not found")

    if not is_restaurant_open(restaurant):
        raise ValueError("This restaurant is currently closed")

    safe_dishes = filter_dishes(
        [dish],
        diet=diet,
        allergens=allergens
    )

    if not safe_dishes:
        raise ValueError(
            "This dish violates your dietary or allergy restrictions"
        )

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO cart_items (user_id, dish_id, quantity)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, dish_id)
            DO UPDATE SET quantity = quantity + excluded.quantity
        """, (user_id, dish_id, quantity))

    return get_cart(user_id, dishes)


def get_cart(user_id, dishes):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT dish_id, quantity
            FROM cart_items
            WHERE user_id = ?
        """, (user_id,)).fetchall()

    items = []
    total = 0.0

    for dish_id, quantity in rows:
        dish = next(
            (d for d in dishes if str(d.get("id")) == str(dish_id)),
            None
        )

        if dish is None:
            continue

        price = get_price(dish)
        subtotal = price * quantity

        items.append({
            "dish_id": dish_id,
            "name": dish.get("name"),
            "quantity": quantity,
            "price": price,
            "subtotal": round(subtotal, 2)
        })

        total += subtotal

    return {
        "user_id": user_id,
        "items": items,
        "total_items": sum(item["quantity"] for item in items),
        "total_price": round(total, 2)
    }


def update_quantity(user_id, dish_id, quantity, dishes):
    if quantity < 1:
        raise ValueError("Quantity must be at least 1")

    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE cart_items
            SET quantity = ?
            WHERE user_id = ? AND dish_id = ?
        """, (quantity, user_id, str(dish_id)))

        if cursor.rowcount == 0:
            raise ValueError("Dish is not in the cart")

    return get_cart(user_id, dishes)


def remove_from_cart(user_id, dish_id, dishes):
    with get_connection() as conn:
        cursor = conn.execute("""
            DELETE FROM cart_items
            WHERE user_id = ? AND dish_id = ?
        """, (user_id, str(dish_id)))

        if cursor.rowcount == 0:
            raise ValueError("Dish is not in the cart")

    return get_cart(user_id, dishes)


def clear_cart(user_id):
    with get_connection() as conn:
        conn.execute("""
            DELETE FROM cart_items
            WHERE user_id = ?
        """, (user_id,))

    return {
        "message": "Cart cleared successfully",
        "user_id": user_id
    }
