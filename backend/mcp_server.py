
from services.delivery import calculate_delivery_eta
from mcp.server.fastmcp import FastMCP, Context
from services.orders import confirm_high_value_order as confirm_high_value_order_service
from main import restaurants, dishes, clean_dish
from services.catalog import filter_dishes, is_restaurant_open
from services.cart import add_to_cart as add_dish_to_cart, get_cart
from services.orders import (
    orders as order_records,
    preview_order,
    place_order,
    track_order,
    cancel_order
)
from services.auth import get_user_from_token, get_user_profile

mcp = FastMCP(
    "Twiggy Genie",
    host="127.0.0.1",
    port=8001
)


def get_authenticated_user(ctx: Context):
    request = ctx.request_context.request

    if request is None:
        raise ValueError("Authentication required")

    authorization = request.headers.get("authorization", "")

    if not authorization.startswith("Bearer "):
        raise ValueError("Missing Bearer token")

    token = authorization.split(" ", 1)[1].strip()

    if not token:
        raise ValueError("Invalid Bearer token")

    user_id = get_user_from_token(token)
    profile = get_user_profile(user_id)

    return user_id, profile





@mcp.tool()
def search_restaurants(
    cuisine: str = "",
    diet: str = "",
    max_price: float = 0,
    min_rating: float = 0,
    max_eta: int = 0,
    restaurant_name: str = "",
    ctx: Context = None
) -> dict:
    try:
        user_id, profile = get_authenticated_user(ctx)
        results = []
        profile_diet = profile["diet"].lower().strip()
        requested_diet = diet.lower().strip() if diet else profile_diet

        diet_aliases = {
            "vegetarian": "veg",
            "non-vegetarian": "nonveg",
            "non vegetarian": "nonveg",
            
            "jain": "jain",
            "eggetarian": "eggetarian"
        }

        requested_diet = diet_aliases.get(requested_diet, requested_diet)
        allowed_diets = {
            "veg": ["veg", "jain"],
            "jain": ["jain"],
            "eggetarian": ["eggetarian", "veg", "jain"],
            "nonveg": ["veg", "jain", "eggetarian", "nonveg"]
        }

        if profile_diet not in allowed_diets:
            return {"error": "Invalid saved diet preference"}

        if requested_diet not in allowed_diets[profile_diet]:
            return {
                "error": "Requested diet conflicts with your saved profile"
            }

        selected_diet = requested_diet

        for restaurant in restaurants:
            if profile["city"].lower() != str(restaurant.get("city", "")).lower():
                 continue

            if restaurant_name and restaurant_name.lower() not in str(restaurant.get("name", "")).lower():
                 continue

            if cuisine and cuisine.lower() not in str(restaurant.get("cuisine", "")).lower():
                  continue

            if not is_restaurant_open(restaurant) and not restaurant_name:
                   continue

            if float(restaurant.get("rating") or 0) < min_rating:
                continue

            restaurant_dishes = [
                clean_dish(d)
                for d in dishes
                if d.get("restaurant_id") == restaurant.get("id")
            ]

            safe_dishes = filter_dishes(
                restaurant_dishes,
                diet=selected_diet,
                allergens=profile["allergens"],
                max_price=max_price if max_price > 0 else None
            )

            if not safe_dishes:
                continue

            restaurant_result = dict(restaurant)

            if (
                profile.get("latitude") is not None
                and profile.get("longitude") is not None
            ):
                fastest_dish = min(
                    safe_dishes,
                    key=lambda d: int(d.get("prep_minutes") or 0)
                )

                eta = calculate_delivery_eta(
                    restaurant,
                    profile,
                    fastest_dish.get("prep_minutes", 0)
                )

                restaurant_result["delivery_eta"] = eta

                if max_eta > 0 and eta["delivery_eta_minutes"] > max_eta:
                    continue
            else:
                restaurant_result["delivery_eta"] = None

                if max_eta > 0:
                    continue

            results.append(restaurant_result)

        return {
            "count": len(results),
            "filters": {
                "cuisine": cuisine,
                "diet": selected_diet,
                "max_price": max_price,
                "min_rating": min_rating,
                "max_eta": max_eta
            },
            "restaurants": results
        }

    except (ValueError, TypeError) as error:
        return {"error": str(error)}

@mcp.tool()
def get_menu(
    restaurant_id: str,
    ctx: Context = None
) -> dict:
    try:
        user_id, profile = get_authenticated_user(ctx)
   

        # Normalize restaurant ID
        restaurant_id = str(restaurant_id).strip().upper()

        if restaurant_id.isdigit():
           restaurant_id = f"R{restaurant_id}"

        restaurant = next(
            (r for r in restaurants if r.get("id") == restaurant_id),
            None
        )

        if restaurant is None:
            return {"error": "Restaurant not found"}

     
        menu = [
            clean_dish(d)
            for d in dishes
            if d.get("restaurant_id") == restaurant_id
        ]

        safe_menu = filter_dishes(
            menu,
            diet=profile["diet"],
            allergens=profile["allergens"]
        )

        restaurant_result = dict(restaurant)
        delivery_eta = None

        if (
            profile.get("latitude") is not None
            and profile.get("longitude") is not None
            and safe_menu
        ):
            fastest_dish = min(
                safe_menu,
                key=lambda d: int(d.get("prep_minutes") or 0)
            )

            delivery_eta = calculate_delivery_eta(
                restaurant,
                profile,
                fastest_dish.get("prep_minutes", 0)
            )

        restaurant_result["delivery_eta"] = delivery_eta

        return {
            "restaurant": restaurant_result,
            "total_dishes": len(safe_menu),
            "menu": safe_menu
        }

    except ValueError as error:
        return {"error": str(error)}

@mcp.tool()
def add_to_cart(
    dish_id: str,
    quantity: int = 1,
    ctx: Context = None
) -> dict:
    try:
        user_id, profile = get_authenticated_user(ctx)

        return add_dish_to_cart(
            user_id=user_id,
            dish_id=dish_id,
            quantity=quantity,
            dishes=dishes,
            restaurants=restaurants,
            diet=profile["diet"],
            allergens=profile["allergens"]
        )

    except ValueError as error:
        return {"error": str(error)}


@mcp.tool()
def view_cart(ctx: Context = None) -> dict:
    try:
        user_id, profile = get_authenticated_user(ctx)
        return get_cart(user_id, dishes)

    except ValueError as error:
        return {"error": str(error)}



@mcp.tool()
def preview_order(ctx: Context = None) -> dict:
    try:
        user_id, profile = get_authenticated_user(ctx)
        return preview_order_service(user_id, dishes)

    except ValueError as error:
        return {"error": str(error)}
@mcp.tool()
def confirm_high_value_order(
    confirmation_id: str,
    ctx: Context = None
) -> dict:
    try:
        user_id, profile = get_authenticated_user(ctx)

        return confirm_high_value_order_service(
            user_id,
            confirmation_id
        )

    except ValueError as error:
        return {"error": str(error)}

@mcp.tool()
def place_order(
    confirmation_id: str,
    ctx: Context = None
) -> dict:
    try:
        user_id, profile = get_authenticated_user(ctx)

        return place_order_service(
            user_id,
            confirmation_id,
            dishes
        )

    except ValueError as error:
        return {"error": str(error)}


@mcp.tool()
def track_order(
    order_id: str,
    ctx: Context = None
) -> dict:
    try:
        user_id, profile = get_authenticated_user(ctx)

        order = order_records.get(order_id)

        if not order:
            return {"error": "Order not found"}

        if order["user_id"] != user_id:
            return {"error": "You cannot track another user's order"}

        return track_order_service(order_id)

    except ValueError as error:
        return {"error": str(error)}


@mcp.tool()
def cancel_order(
    order_id: str,
    ctx: Context = None
) -> dict:
    try:
        user_id, profile = get_authenticated_user(ctx)
        return cancel_order_service(order_id, user_id)

    except ValueError as error:
        return {"error": str(error)}


from services.orders import (
    preview_order as preview_order_service,
    place_order as place_order_service,
    track_order as track_order_service,
    cancel_order as cancel_order_service
)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
