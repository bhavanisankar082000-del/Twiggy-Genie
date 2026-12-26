
import math


def calculate_distance_km(lat1, lon1, lat2, lon2):
    earth_radius = 6371

    lat1 = math.radians(float(lat1))
    lon1 = math.radians(float(lon1))
    lat2 = math.radians(float(lat2))
    lon2 = math.radians(float(lon2))

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return earth_radius * c


def calculate_delivery_eta(restaurant, profile, prep_minutes):
    restaurant_lat = restaurant.get("lat")
    restaurant_lon = restaurant.get("lng")

    customer_lat = profile.get("latitude")
    customer_lon = profile.get("longitude")

    if None in (
        restaurant_lat,
        restaurant_lon,
        customer_lat,
        customer_lon
    ):
        raise ValueError("Restaurant or customer location is missing")

    distance = calculate_distance_km(
        restaurant_lat,
        restaurant_lon,
        customer_lat,
        customer_lon
    )

    road_distance = distance * 1.3

    average_speed = 25

    travel_minutes = math.ceil(
        (road_distance / average_speed) * 60
    )

    total_eta = int(prep_minutes) + travel_minutes

    return {
        "distance_km": round(road_distance, 2),
        "prep_minutes": int(prep_minutes),
        "travel_minutes": travel_minutes,
        "delivery_eta_minutes": total_eta
    }
