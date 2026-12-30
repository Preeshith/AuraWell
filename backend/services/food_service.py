"""Food logging service enforcing user ownership and backend nutrition calculations."""

from datetime import date
from typing import List, Optional
from sqlalchemy.orm import Session

from backend.models.models import FoodLog
from backend.schemas.logs import FoodLogCreate, FoodLogUpdate
from backend.services.nutrition_service import calculate_nutrition


def create_food_log(
    db: Session,
    user_id: int,
    payload: FoodLogCreate,
    logged_via: str = "manual",
) -> FoodLog:
    nutrition = calculate_nutrition(
        food_name=payload.food_name,
        quantity=payload.quantity,
        matched_key=payload.matched_food_key,
        serving_unit=payload.serving_unit,
    )
    entry = FoodLog(
        user_id=user_id,
        log_date=payload.log_date or date.today(),
        meal_type=payload.meal_type,
        food_name=payload.food_name.strip(),
        matched_food_key=nutrition["matched_food_key"],
        quantity=payload.quantity,
        serving_unit=nutrition["serving_unit"],
        serving_grams=nutrition["serving_grams"],
        calories_est=nutrition["calories_est"],
        protein_g=nutrition["protein_g"],
        carbs_g=nutrition["carbs_g"],
        fat_g=nutrition["fat_g"],
        fiber_g=nutrition["fiber_g"],
        nutrition_source=nutrition["nutrition_source"],
        uncertainty_note=nutrition["uncertainty_note"],
        notes=payload.notes,
        logged_via=logged_via,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def list_food_logs(
    db: Session,
    user_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> List[FoodLog]:
    query = db.query(FoodLog).filter(FoodLog.user_id == user_id)
    if start_date:
        query = query.filter(FoodLog.log_date >= start_date)
    if end_date:
        query = query.filter(FoodLog.log_date <= end_date)
    return query.order_by(FoodLog.log_date.desc(), FoodLog.created_at.desc()).all()


def update_food_log(
    db: Session,
    user_id: int,
    log_id: int,
    payload: FoodLogUpdate,
) -> Optional[FoodLog]:
    entry = db.query(FoodLog).filter(FoodLog.id == log_id, FoodLog.user_id == user_id).first()
    if not entry:
        return None

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(entry, field, value)

    # Recalculate nutrition when food name, matched key, quantity, or unit changes
    if any(k in data for k in ("food_name", "matched_food_key", "quantity", "serving_unit")):
        nutrition = calculate_nutrition(
            food_name=entry.food_name,
            quantity=entry.quantity,
            matched_key=entry.matched_food_key,
            serving_unit=entry.serving_unit,
        )
        entry.matched_food_key = nutrition["matched_food_key"]
        entry.serving_unit = nutrition["serving_unit"]
        entry.serving_grams = nutrition["serving_grams"]
        entry.calories_est = nutrition["calories_est"]
        entry.protein_g = nutrition["protein_g"]
        entry.carbs_g = nutrition["carbs_g"]
        entry.fat_g = nutrition["fat_g"]
        entry.fiber_g = nutrition["fiber_g"]
        entry.nutrition_source = nutrition["nutrition_source"]
        entry.uncertainty_note = nutrition["uncertainty_note"]

    db.commit()
    db.refresh(entry)
    return entry


def delete_food_log(db: Session, user_id: int, log_id: int) -> bool:
    entry = db.query(FoodLog).filter(FoodLog.id == log_id, FoodLog.user_id == user_id).first()
    if not entry:
        return False
    db.delete(entry)
    db.commit()
    return True
