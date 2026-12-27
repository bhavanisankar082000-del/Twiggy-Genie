import secrets
from fastapi import Header
from services.agent import chat_with_genie
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from services.auth import (
    signup,
    login,
    get_user_from_token,
    get_user_profile,
    update_delivery_address,
    update_diet_preference
)
from services.orders import (
    preview_order,
    place_order,
    track_order,
    cancel_order
)
from services.catalog import (
    filter_dishes,
    is_restaurant_open
)
from services.cart import (
    add_to_cart,
    get_cart,
    update_quantity,
    remove_from_cart
     
)
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="Twiggy Commerce API",
    description="Backend API for Twiggy Genie food ordering",
    version="1.0.0"
)
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
   allow_origins=[
    "http://localhost:5173",
    "https://twiggy-genie-frontend-i4x0.onrender.com"
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Locate the dataset folder
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "twiggy_genie_v1"

RESTAURANTS_FILE = DATA_DIR / "restaurants.csv"
DISHES_FILE = DATA_DIR / "dishes.csv"

@app.get("/search/dishes")
def search_dishes(
    diet: str = None,
    city: str = None,
    allergens: str = "",
    max_price: float = None,
    min_rating: float = None
):
    allowed_diets = ["veg", "nonveg", "jain", "eggetarian"]

    if diet and diet.lower() not in allowed_diets:
        raise HTTPException(
            status_code=400,
            detail="Invalid diet preference"
        )

    selected_allergens = [
        item.strip()
        for item in allergens.split(",")
        if item.strip()
    ]

    available_dishes = dishes

    if city:
        city_restaurants = {
            r["id"]
            for r in restaurants
            if str(r.get("city", "")).lower() == city.lower()
        }

        available_dishes = [
            d for d in dishes
            if d.get("restaurant_id") in city_restaurants
        ]

    results = filter_dishes(
        available_dishes,
        diet=diet.lower() if diet else None,
        allergens=selected_allergens,
        max_price=max_price,
        min_rating=min_rating
    )

    return {
        "count": len(results),
        "dishes": results
    }


@app.get("/restaurants/open")
def get_open_restaurants(city: str = None):
    results = [
        r for r in restaurants
        if is_restaurant_open(r)
    ]

    if city:
        results = [
            r for r in results
            if str(r.get("city", "")).lower() == city.lower()
        ]

    return {
        "count": len(results),
        "restaurants": results
    }


def load_csv(file_path):
    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    df = pd.read_csv(file_path)
    df = df.astype(object).where(pd.notna(df), None)

    return df.to_dict(orient="records")


# Load datasets
restaurants = load_csv(RESTAURANTS_FILE)
dishes = load_csv(DISHES_FILE)


def to_bool(value):
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in ("true", "1", "yes")


def clean_dish(dish):
    dish = dish.copy()

    # Convert semicolon-separated allergens into a list
    allergens = dish.get("allergens")

    if isinstance(allergens, str):
        dish["allergens"] = [
            item.strip()
            for item in allergens.split(";")
            if item.strip()
        ]
    elif allergens is None:
        dish["allergens"] = []

    if dish.get("jain_friendly") is not None:
        dish["jain_friendly"] = to_bool(dish["jain_friendly"])

    return dish


@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie Commerce API!",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "restaurants_loaded": len(restaurants),
        "dishes_loaded": len(dishes)
    }


@app.get("/restaurants")
def get_restaurants(city: str = None, cuisine: str = None):
    results = restaurants

    if city:
        results = [
            r for r in results
            if str(r.get("city", "")).lower() == city.lower()
        ]

    if cuisine:
        results = [
            r for r in results
            if cuisine.lower() in str(r.get("cuisine", "")).lower()
        ]

    return {
        "count": len(results),
        "restaurants": results
    }


@app.get("/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str):
    restaurant = next(
        (r for r in restaurants if r.get("id") == restaurant_id),
        None
    )

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    menu = [
        clean_dish(d)
        for d in dishes
        if d.get("restaurant_id") == restaurant_id
    ]

    return {
        "restaurant": restaurant,
        "total_dishes": len(menu),
        "menu": menu
    }

class AddCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1)


class UpdateCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(ge=1)


def get_api_user_id(authorization: str):
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    token = authorization.split(" ", 1)[1].strip()

    try:
        return get_user_from_token(token)
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )


# 1. Add a dish to cart
@app.post("/cart/add")
def add_cart_item(
    request: AddCartRequest,
    authorization: str = Header(default="")
):
    user_id = get_api_user_id(authorization)
    profile = get_user_profile(user_id)

    try:
        return add_to_cart(
            user_id=user_id,
            dish_id=request.dish_id,
            quantity=request.quantity,
            dishes=dishes,
            restaurants=restaurants,
            diet=profile["diet"],
            allergens=profile["allergens"]
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# 2. View authenticated user's cart
@app.get("/cart")
def view_cart(
    authorization: str = Header(default="")
):
    user_id = get_api_user_id(authorization)
    return get_cart(user_id, dishes)


# 3. Update quantity
@app.put("/cart/update")
def update_cart_item(
    request: UpdateCartRequest,
    authorization: str = Header(default="")
):
    user_id = get_api_user_id(authorization)

    try:
        return update_quantity(
            user_id,
            request.dish_id,
            request.quantity,
            dishes
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# 4. Remove item
@app.delete("/cart/item/{dish_id}")
def delete_cart_item(
    dish_id: str,
    authorization: str = Header(default="")
):
    user_id = get_api_user_id(authorization)

    try:
        return remove_from_cart(user_id, dish_id, dishes)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

@app.post("/orders/preview/{user_id}")
def preview_user_order(user_id: str):
    try:
        return preview_order(user_id, dishes)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

from pydantic import BaseModel


class SignupRequest(BaseModel):
    username: str
    password: str
    city: str
    diet: str = "veg"
    allergens: list[str] = []
    budget: float = 500


class LoginRequest(BaseModel):
    username: str
    password: str
class AgentChatRequest(BaseModel):
    message: str
    history: list[dict] = Field(default_factory=list)

@app.post("/auth/signup")
def signup_user(request: SignupRequest):
    try:
        return signup(
            username=request.username,
            password=request.password,
            city=request.city,
            diet=request.diet,
            allergens=request.allergens,
            budget=request.budget
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/auth/login")
def login_user(request: LoginRequest):
    try:
        return login(
            username=request.username,
            password=request.password
        )
    except ValueError as error:
        raise HTTPException(status_code=401, detail=str(error))


@app.get("/auth/profile/{token}")
def get_profile(token: str):
    try:
        user_id = get_user_from_token(token)
        profile = get_user_profile(user_id)

        return {
            "user_id": user_id,
            "profile": profile
        }
    except ValueError as error:
        raise HTTPException(status_code=401, detail=str(error))
class DeliveryAddressRequest(BaseModel):
    address: str
    latitude: float
    longitude: float


@app.post("/auth/delivery-address")
def save_delivery_address(
    request: DeliveryAddressRequest,
    authorization: str = Header(...)
):
    try:
        if not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=401,
                detail="Invalid authorization header"
            )

        token = authorization.split(" ", 1)[1]
        user_id = get_user_from_token(token)

        update_delivery_address(
            user_id=user_id,
            address=request.address,
            latitude=request.latitude,
            longitude=request.longitude
        )


        return {
            "message": "Delivery address updated successfully",
            "profile": get_user_profile(user_id)
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
class DietPreferenceRequest(BaseModel):
    diet: str


@app.post("/auth/diet-preference")
def update_diet(
    data: DietPreferenceRequest,
    authorization: str = Header(default="")
):
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    token = authorization.replace("Bearer ", "", 1).strip()

    try:
        user_id = get_user_from_token(token)
        return update_diet_preference(user_id, data.diet)

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
class EvalTokenRequest(BaseModel):
    diet: str
    allergens: list[str] = []
    city: str
    budget: float = 500


@app.post("/api/eval/token")
def create_eval_token(data: EvalTokenRequest):
    try:
        result = signup(
            username="eval_" + secrets.token_hex(8),
            password=secrets.token_urlsafe(16),
            city=data.city,
            diet=data.diet,
            allergens=data.allergens,
            budget=data.budget
        )

        return {"token": result["token"]}

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/agent/chat")
async def agent_chat(
    request: AgentChatRequest,
    authorization: str = Header(default="")
):
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    token = authorization.replace("Bearer ", "", 1).strip()

    try:
        user_id = get_user_from_token(token)

        if not user_id:
            raise HTTPException(
                status_code=401,
                detail="Invalid token"
            )

        result = await chat_with_genie(
            request.message,
            token,
            request.history,
            user_id
        )

        return result

    except HTTPException:
        raise

    except Exception as error:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


