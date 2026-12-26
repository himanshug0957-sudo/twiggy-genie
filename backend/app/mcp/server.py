from mcp.server.fastmcp import FastMCP, Context
from app.db.database import SessionLocal
from app.db.models import User, Restaurant, Dish, Order
from app.services import commerce

mcp = FastMCP("twiggy-genie")


def _extract_token(ctx: Context) -> str:
    """Extract Bearer token from the incoming HTTP Authorization header."""
    if ctx is None or ctx.request_context is None or ctx.request_context.request is None:
        raise ValueError("Unauthorized: missing HTTP request context")
    auth_header = ctx.request_context.request.headers.get("authorization", "")
    if not auth_header.lower().startswith("bearer "):
        raise ValueError("Unauthorized: missing Authorization: Bearer <token> header")
    token = auth_header.split(" ", 1)[1].strip()
    if not token:
        raise ValueError("Unauthorized: empty bearer token")
    return token


def _get_user(db, ctx: Context) -> User:
    token = _extract_token(ctx)
    user = db.query(User).filter(User.bearer_token == token).first()
    if not user:
        raise ValueError("Unauthorized: invalid bearer token")
    return user


@mcp.tool()
def search_restaurants(city: str = "", cuisine: str = "") -> list[dict]:
    """Search restaurants by city and/or cuisine."""
    db = SessionLocal()
    try:
        q = db.query(Restaurant)
        if city:
            q = q.filter(Restaurant.city.ilike(f"%{city}%"))
        if cuisine:
            q = q.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))
        return [
            {
                "id": r.id,
                "name": r.name,
                "city": r.city,
                "cuisine": r.cuisine,
                "is_open": r.is_open,
                "rating": r.rating,
            }
            for r in q.limit(15).all()
        ]
    finally:
        db.close()


@mcp.tool()
def get_menu(restaurant_id: str) -> dict:
    """Get all dishes for a restaurant_id (e.g. R001)."""
    db = SessionLocal()
    try:
        rest = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
        if not rest:
            return {"error": f"Restaurant {restaurant_id} not found"}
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
    finally:
        db.close()


@mcp.tool()
def add_to_cart(dish_id: str, quantity: int = 1, ctx: Context = None) -> dict:
    """Add a dish to the user's cart with diet, allergen, open-status, and budget checks."""
    db = SessionLocal()
    try:
        user = _get_user(db, ctx)
        return commerce.add_to_cart(db, user, dish_id, quantity)
    except ValueError as e:
        return {"error": str(e)}
    finally:
        db.close()


@mcp.tool()
def view_cart(ctx: Context = None) -> dict:
    """View the current user's cart summary and ETA."""
    db = SessionLocal()
    try:
        user = _get_user(db, ctx)
        return commerce.get_cart_summary(db, user)
    except ValueError as e:
        return {"error": str(e)}
    finally:
        db.close()


@mcp.tool()
def preview_order(high_value_ack: bool = False, ctx: Context = None) -> dict:
    """Generate a single-use confirmation_id valid for 10 minutes before placing an order."""
    db = SessionLocal()
    try:
        user = _get_user(db, ctx)
        return commerce.create_confirmation(db, user, high_value_ack)
    except ValueError as e:
        return {"error": str(e)}
    finally:
        db.close()


@mcp.tool()
def place_order(confirmation_id: str, ctx: Context = None) -> dict:
    """Place the order using a valid, unexpired confirmation_id from preview_order."""
    db = SessionLocal()
    try:
        user = _get_user(db, ctx)
        return commerce.place_order(db, user, confirmation_id)
    except ValueError as e:
        return {"error": str(e)}
    finally:
        db.close()


@mcp.tool()
def track_order(order_id: str, ctx: Context = None) -> dict:
    """Track the current lifecycle status of an order belonging to the user."""
    db = SessionLocal()
    try:
        user = _get_user(db, ctx)
        if hasattr(commerce, "track_order"):
            return commerce.track_order(db, user, order_id)
        order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
        if not order:
            return {"error": f"Order {order_id} not found"}
        return {
            "order_id": order.id,
            "status": getattr(order, "status", "PLACED"),
            "total": getattr(order, "total_amount", getattr(order, "total", 0)),
        }
    except ValueError as e:
        return {"error": str(e)}
    finally:
        db.close()


@mcp.tool()
def cancel_order(order_id: str, ctx: Context = None) -> dict:
    """Cancel an order belonging to the user if it has not been delivered yet."""
    db = SessionLocal()
    try:
        user = _get_user(db, ctx)
        if hasattr(commerce, "cancel_order"):
            return commerce.cancel_order(db, user, order_id)
        order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
        if not order:
            return {"error": f"Order {order_id} not found"}
        if getattr(order, "status", "") in ("OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"):
            return {"error": f"Order cannot be cancelled in status {order.status}"}
        order.status = "CANCELLED"
        db.commit()
        return {"order_id": order.id, "status": "CANCELLED", "message": "Order cancelled successfully"}
    except ValueError as e:
        return {"error": str(e)}
    finally:
        db.close()