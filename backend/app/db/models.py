import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, Text,
    ForeignKey, DateTime, JSON
)
from .database import Base

def now_utc():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    name = Column(String, default="Twiggy User")
    address = Column(String, default="MG Road")
    city = Column(String, nullable=False, default="Bengaluru")
    lat = Column(Float, default=12.9716)
    lng = Column(Float, default=77.5946)
    diet = Column(String, nullable=False, default="veg")  # jain | veg | eggetarian | nonveg
    allergens = Column(JSON, default=list)                # e.g. ["peanuts", "dairy"]
    budget = Column(Integer, default=500)
    bearer_token = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=now_utc)

class Restaurant(Base):
    __tablename__ = "restaurants"
    id = Column(String, primary_key=True)                 # R001 .. R120
    name = Column(String, nullable=False)
    city = Column(String, nullable=False, index=True)
    cuisine = Column(String, nullable=False, index=True)
    description = Column(Text, default="")
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    rating = Column(Float, default=4.0)
    open_hours = Column(String, default="10:00-23:00")
    is_open = Column(Boolean, default=True)
    price_band = Column(Integer, default=2)

class Dish(Base):
    __tablename__ = "dishes"
    id = Column(String, primary_key=True)                 # D0001 .. D3000
    restaurant_id = Column(String, ForeignKey("restaurants.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    veg_type = Column(String, nullable=False, index=True) # veg | egg | nonveg
    jain_friendly = Column(Boolean, default=False)
    spice_level = Column(Integer, default=2)              # 1..5
    allergens = Column(JSON, default=list)
    price = Column(Integer, nullable=False)
    prep_minutes = Column(Integer, default=20)
    rating = Column(Float, default=4.0)

class CartItem(Base):
    __tablename__ = "cart_items"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    dish_id = Column(String, ForeignKey("dishes.id"), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=now_utc)

class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    cart_snapshot = Column(JSON, nullable=False)
    total_amount = Column(Integer, nullable=False)
    high_value_ack = Column(Boolean, default=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=now_utc)

class Order(Base):
    __tablename__ = "orders"
    id = Column(String, primary_key=True, default=lambda: f"ORD-{uuid.uuid4().hex[:8].upper()}")
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    confirmation_id = Column(String, ForeignKey("order_confirmations.id"), nullable=False)
    items = Column(JSON, nullable=False)
    total_amount = Column(Integer, nullable=False)
    status = Column(String, default="PLACED", nullable=False)
    placed_at = Column(DateTime(timezone=True), default=now_utc)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)