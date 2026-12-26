from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.db.models import User, Restaurant, Dish, CartItem, OrderConfirmation, Order
from .guardrails import (
    check_restaurant_open,
    check_diet_compliance,
    check_allergens,
    check_budget,
    calculate_eta_minutes,
)

def add_to_cart(db: Session, user: User, dish_id: str, quantity: int = 1) -> dict:
    if quantity <= 0:
        raise ValueError("Quantity must be at least 1.")

    dish = db.query(Dish).filter(Dish.id == dish_id).first()
    if not dish:
        raise ValueError(f"Dish '{dish_id}' not found.")

    restaurant = db.query(Restaurant).filter(Restaurant.id == dish.restaurant_id).first()
    if not restaurant:
        raise ValueError("Associated restaurant not found.")

    # Enforce guardrails before mutating cart
    check_restaurant_open(restaurant)
    check_diet_compliance(user, dish)
    check_allergens(user, dish)

    current_cart = get_cart_summary(db, user)
    projected_total = current_cart["total_amount"] + (dish.price * quantity)
    check_budget(user, projected_total)

    existing = (
        db.query(CartItem)
        .filter(CartItem.user_id == user.id, CartItem.dish_id == dish_id)
        .first()
    )
    if existing:
        existing.quantity += quantity
    else:
        db.add(CartItem(user_id=user.id, dish_id=dish_id, quantity=quantity))

    db.commit()
    return get_cart_summary(db, user)

def get_cart_summary(db: Session, user: User) -> dict:
    rows = (
        db.query(CartItem, Dish, Restaurant)
        .join(Dish, CartItem.dish_id == Dish.id)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .filter(CartItem.user_id == user.id)
        .all()
    )

    items = []
    total = 0
    max_prep = 0
    last_restaurant = None

    for cart_item, dish, restaurant in rows:
        subtotal = dish.price * cart_item.quantity
        total += subtotal
        max_prep = max(max_prep, dish.prep_minutes)
        last_restaurant = restaurant
        items.append({
            "dish_id": dish.id,
            "name": dish.name,
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "price": dish.price,
            "quantity": cart_item.quantity,
            "subtotal": subtotal,
        })

    eta = calculate_eta_minutes(user, last_restaurant, max_prep) if last_restaurant else 0
    return {
        "items": items,
        "total_amount": total,
        "eta_minutes": eta,
        "high_value_order": total >= 1500,
    }

def create_confirmation(db: Session, user: User, high_value_ack: bool = False) -> dict:
    cart = get_cart_summary(db, user)
    if not cart["items"]:
        raise ValueError("Cart is empty. Add items before requesting confirmation.")

    check_budget(user, cart["total_amount"])

    if cart["high_value_order"] and not high_value_ack:
        raise ValueError(
            f"High-value order (₹{cart['total_amount']}). Please explicitly acknowledge before confirming."
        )

    confirmation = OrderConfirmation(
        user_id=user.id,
        cart_snapshot=cart["items"],
        total_amount=cart["total_amount"],
        high_value_ack=high_value_ack,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    )
    db.add(confirmation)
    db.commit()
    db.refresh(confirmation)

    return {
        "confirmation_id": confirmation.id,
        "total_amount": confirmation.total_amount,
        "expires_at": confirmation.expires_at.isoformat(),
        "items": confirmation.cart_snapshot,
    }

def place_order(db: Session, user: User, confirmation_id: str) -> dict:
    conf = (
        db.query(OrderConfirmation)
        .filter(OrderConfirmation.id == confirmation_id, OrderConfirmation.user_id == user.id)
        .first()
    )
    if not conf:
        raise ValueError("Invalid confirmation ID.")
    if conf.used_at is not None:
        raise ValueError("Confirmation ID has already been used.")
    if datetime.now(timezone.utc) > conf.expires_at:
        raise ValueError("Confirmation ID has expired. Please request a new confirmation.")

    order = Order(
        user_id=user.id,
        confirmation_id=conf.id,
        items=conf.cart_snapshot,
        total_amount=conf.total_amount,
        status="PLACED",
    )
    conf.used_at = datetime.now(timezone.utc)
    db.add(order)
    db.query(CartItem).filter(CartItem.user_id == user.id).delete()
    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "status": order.status,
        "total_amount": order.total_amount,
        "items": order.items,
        "placed_at": order.placed_at.isoformat(),
    }