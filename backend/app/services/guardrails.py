import math
from app.db.models import User, Restaurant, Dish

def check_restaurant_open(restaurant: Restaurant) -> None:
    if not restaurant.is_open:
        raise ValueError(f"Restaurant '{restaurant.name}' ({restaurant.id}) is currently closed and cannot take orders.")

def check_diet_compliance(user: User, dish: Dish) -> None:
    diet = (user.diet or "veg").lower()
    veg_type = (dish.veg_type or "").lower()

    if diet == "jain" and not dish.jain_friendly:
        raise ValueError(f"Guardrail violation: '{dish.name}' is not Jain-friendly.")
    if diet == "veg" and veg_type != "veg":
        raise ValueError(f"Guardrail violation: '{dish.name}' is {veg_type}, but your diet is veg.")
    if diet == "eggetarian" and veg_type == "nonveg":
        raise ValueError(f"Guardrail violation: '{dish.name}' is nonveg, which violates your eggetarian diet.")

def check_allergens(user: User, dish: Dish) -> None:
    user_allergens = {a.strip().lower() for a in (user.allergens or [])}
    dish_allergens = {a.strip().lower() for a in (dish.allergens or [])}
    conflict = user_allergens.intersection(dish_allergens)
    if conflict:
        raise ValueError(
            f"Allergen alert: '{dish.name}' contains {', '.join(sorted(conflict))}, "
            f"which is in your restricted allergen list."
        )

def check_budget(user: User, projected_total: int) -> None:
    if user.budget and projected_total > user.budget:
        raise ValueError(
            f"Budget exceeded: Cart total ₹{projected_total} exceeds your budget limit of ₹{user.budget}."
        )

def calculate_eta_minutes(user: User, restaurant: Restaurant, max_prep_minutes: int) -> int:
    # Haversine distance in km
    R = 6371.0
    dlat = math.radians(restaurant.lat - user.lat)
    dlng = math.radians(restaurant.lng - user.lng)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(user.lat))
        * math.cos(math.radians(restaurant.lat))
        * math.sin(dlng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance_km = R * c
    travel_minutes = max(5, round(distance_km * 4))  # ~15 km/h city average
    return int(max_prep_minutes + travel_minutes)