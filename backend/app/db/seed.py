import json
from pathlib import Path
from .database import Base, engine, SessionLocal
from .models import Restaurant, Dish

DATA_DIR = Path(__file__).resolve().parents[3] / "data"

def seed():
    print("Creating tables in Neon Postgres...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        restaurants = json.loads((DATA_DIR / "restaurants.json").read_text(encoding="utf-8"))
        dishes = json.loads((DATA_DIR / "dishes.json").read_text(encoding="utf-8"))

        for r in restaurants:
            obj = Restaurant(
                id=r["id"],
                name=r["name"],
                city=r["city"],
                cuisine=r["cuisine"],
                description=r.get("description", ""),
                lat=r["lat"],
                lng=r["lng"],
                rating=r.get("rating", 4.0),
                open_hours=r.get("open_hours", "10:00-23:00"),
                is_open=r.get("is_open", True),
                price_band=r.get("price_band", 2),
            )
            db.merge(obj)
        db.commit()
        print(f"Seeded {len(restaurants)} restaurants.")

        for d in dishes:
            obj = Dish(
                id=d["id"],
                restaurant_id=d["restaurant_id"],
                name=d["name"],
                veg_type=d["veg_type"],
                jain_friendly=d.get("jain_friendly", False),
                spice_level=d.get("spice_level", 2),
                allergens=d.get("allergens", []),
                price=d["price"],
                prep_minutes=d.get("prep_minutes", 20),
                rating=d.get("rating", 4.0),
            )
            db.merge(obj)
        db.commit()
        print(f"Seeded {len(dishes)} dishes.")
    finally:
        db.close()

if __name__ == "__main__":
    seed()