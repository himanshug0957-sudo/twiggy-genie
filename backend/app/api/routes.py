import hashlib
import secrets
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User, Restaurant, Dish
from app.services import commerce

router = APIRouter()
security = HTTPBearer(auto_error=False)


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    user = db.query(User).filter(User.bearer_token == token).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


# ---------- Schemas ----------

class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str = "User"
    city: str = "Bengaluru"
    diet: str = "veg"
    allergens: List[str] = []
    budget: int = 500


class LoginRequest(BaseModel):
    email: str
    password: str


class EvalTokenRequest(BaseModel):
    diet: str = "veg"
    allergens: List[str] = []
    city: str = "Bengaluru"
    budget: int = 500


class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = 1


class PreviewOrderRequest(BaseModel):
    high_value_ack: bool = False


class PlaceOrderRequest(BaseModel):
    confirmation_id: str


# ---------- Auth & Eval Endpoints ----------

@router.post("/api/auth/register")
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        # Update profile preferences & return existing token for smooth demo/re-login
        existing.name = payload.name or existing.name
        existing.city = payload.city
        existing.diet = payload.diet
        existing.allergens = payload.allergens
        existing.budget = payload.budget
        db.commit()
        db.refresh(existing)
        return {
            "user_id": existing.id,
            "email": existing.email,
            "name": existing.name,
            "city": existing.city,
            "diet": existing.diet,
            "budget": existing.budget,
            "bearer_token": existing.bearer_token,
            "token": existing.bearer_token,
        }

    token = secrets.token_urlsafe(32)
    user_kwargs = dict(
        email=payload.email,
        name=payload.name,
        city=payload.city,
        diet=payload.diet,
        allergens=payload.allergens,
        budget=payload.budget,
        bearer_token=token,
    )
    if hasattr(User, "password_hash"):
        user_kwargs["password_hash"] = _hash_password(payload.password)

    user = User(**user_kwargs)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {
        "user_id": user.id,
        "email": user.email,
        "name": user.name,
        "city": user.city,
        "diet": user.diet,
        "budget": user.budget,
        "bearer_token": user.bearer_token,
        "token": user.bearer_token,
    }


@router.post("/api/auth/login")
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if hasattr(user, "password_hash") and user.password_hash:
        if user.password_hash != _hash_password(payload.password):
            raise HTTPException(status_code=401, detail="Invalid email or password")
    return {
        "user_id": user.id,
        "email": user.email,
        "name": user.name,
        "city": user.city,
        "diet": user.diet,
        "budget": user.budget,
        "bearer_token": user.bearer_token,
        "token": user.bearer_token,
    }


@router.get("/api/auth/me")
def get_me(user: User = Depends(get_current_user)):
    return {
        "user_id": user.id,
        "email": user.email,
        "name": user.name,
        "city": user.city,
        "diet": user.diet,
        "allergens": user.allergens,
        "budget": user.budget,
    }


@router.post("/api/eval/token")
def create_eval_token(payload: EvalTokenRequest, db: Session = Depends(get_db)):
    """Required contract for automated evaluation tests."""
    token = secrets.token_urlsafe(32)
    eval_email = f"eval_{secrets.token_hex(6)}@twiggy.eval"
    user_kwargs = dict(
        email=eval_email,
        name="Eval User",
        city=payload.city,
        diet=payload.diet,
        allergens=payload.allergens,
        budget=payload.budget,
        bearer_token=token,
    )
    if hasattr(User, "password_hash"):
        user_kwargs["password_hash"] = "eval_only"

    user = User(**user_kwargs)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": token}


# ---------- Commerce Endpoints ----------

@router.get("/api/restaurants")
def list_restaurants(
    city: str = "",
    cuisine: str = "",
    min_rating: float = 0.0,
    db: Session = Depends(get_db),
):
    q = db.query(Restaurant)
    if city:
        q = q.filter(Restaurant.city.ilike(f"%{city}%"))
    if cuisine:
        q = q.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))
    if min_rating > 0:
        q = q.filter(Restaurant.rating >= min_rating)
    return [
        {
            "id": r.id,
            "name": r.name,
            "city": r.city,
            "cuisine": r.cuisine,
            "is_open": r.is_open,
            "rating": r.rating,
        }
        for r in q.limit(20).all()
    ]


@router.get("/api/restaurants/{restaurant_id}/menu")
def get_restaurant_menu(restaurant_id: str, db: Session = Depends(get_db)):
    rest = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not rest:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    dishes = db.query(Dish).filter(Dish.restaurant_id == restaurant_id).all()
    return {
        "restaurant_id": rest.id,
        "restaurant_name": rest.name,
        "is_open": rest.is_open,
        "dishes": [
            {
                "id": d.id,
                "name": d.name,
                "price": d.price,
                "veg_type": d.veg_type,
                "jain_friendly": d.jain_friendly,
                "allergens": d.allergens,
            }
            for d in dishes
        ],
    }


@router.get("/api/cart")
def view_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return commerce.get_cart_summary(db, user)


@router.post("/api/cart/add")
def add_cart_item(
    payload: AddToCartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.add_to_cart(db, user, payload.dish_id, payload.quantity)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/api/orders/preview")
def preview_order(
    payload: PreviewOrderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.create_confirmation(db, user, payload.high_value_ack)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/api/orders/place")
def place_order(
    payload: PlaceOrderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return commerce.place_order(db, user, payload.confirmation_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
