
def is_vegetarian(dish):
    return str(dish.get("veg_type", "")).lower() == "veg"


def is_non_vegetarian(dish):
    return str(dish.get("veg_type", "")).lower() == "nonveg"


def is_jain_friendly(dish):
    value = dish.get("jain_friendly", False)

    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in ("true", "1", "yes")



def has_allergen(dish, allergens):
    dish_allergens = dish.get("allergens") or []

    # Handle empty allergen values
    if isinstance(dish_allergens, str):
        dish_allergens = dish_allergens.split(";")

    # Convert allergen names into lowercase
    dish_allergens = {
        str(item).strip().lower()
        for item in dish_allergens
        if item
    }

    user_allergens = {
        str(item).strip().lower()
        for item in (allergens or [])
        if item
    }

    return bool(dish_allergens.intersection(user_allergens))


def filter_dishes(
    dishes,
    diet=None,
    allergens=None,
    max_price=None,
    min_rating=None
):
    allergens = allergens or []
    results = []

    for dish in dishes:

        # Diet restrictions
        veg_type = str(dish.get("veg_type", "")).lower()

        if diet == "veg" and veg_type != "veg":
            continue

        if diet == "nonveg" and veg_type not in ("nonveg", "egg"):
            continue

        if diet == "jain" and not is_jain_friendly(dish):
            continue

        if diet == "eggetarian" and veg_type == "nonveg":
            continue

        # Allergen protection
        if has_allergen(dish, allergens):
            continue

        # Price filter
        if max_price is not None:
            if float(dish.get("price") or 0) > max_price:
                continue

        # Rating filter
        if min_rating is not None:
            if float(dish.get("rating") or 0) < min_rating:
                continue

        results.append(dish)

    return results


def is_restaurant_open(restaurant):
    value = restaurant.get("is_open", False)

    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in ("true", "1", "yes")
def filter_dishes(
    dishes,
    diet=None,
    allergens=None,
    max_price=None,
    min_rating=None
):
    results = []

    for dish in dishes:

        # Check diet preference
        veg_type = str(dish.get("veg_type", "")).lower()

        if diet == "veg" and veg_type != "veg":
            continue

        if diet == "nonveg" and veg_type not in ["nonveg", "egg"]:
            continue

        if diet == "eggetarian" and veg_type == "nonveg":
            continue

        if diet == "jain" and not (
            str(dish.get("jain_friendly", "")).lower()
            in ["true", "1", "yes"]
        ):
            continue

        # Check allergens
        dish_allergens = dish.get("allergens") or []

        if isinstance(dish_allergens, str):
            dish_allergens = dish_allergens.split(";")

        dish_allergens = {
            item.strip().lower() for item in dish_allergens if item
        }

        user_allergens = {
            item.strip().lower() for item in (allergens or []) if item
        }

        if dish_allergens.intersection(user_allergens):
            continue

        # Check maximum price
        if max_price is not None:
            if float(dish.get("price") or 0) > max_price:
                continue

        # Check minimum rating
        if min_rating is not None:
            if float(dish.get("rating") or 0) < min_rating:
                continue

        results.append(dish)

    return results