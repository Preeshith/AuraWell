"""Food journal and nutrition lookup API routes."""

from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.auth.security import get_current_user
from backend.db.session import get_db
from backend.models.models import User
from backend.schemas.logs import (
    FoodLogCreate,
    FoodLogResponse,
    FoodLogUpdate,
    NutritionItemResponse,
)
from backend.services.food_service import (
    create_food_log,
    delete_food_log,
    list_food_logs,
    update_food_log,
)
from backend.services.nutrition_service import search_foods

router = APIRouter(prefix="/api", tags=["Food & Nutrition"])


@router.get("/nutrition/search", response_model=List[NutritionItemResponse])
def nutrition_search(
    q: str = Query(default="", max_length=100),
    _current_user: User = Depends(get_current_user),
):
    return search_foods(q)


@router.get("/foods", response_model=List[FoodLogResponse])
def get_foods(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_food_logs(db, current_user.id, start_date=start_date, end_date=end_date)


@router.post("/foods", response_model=FoodLogResponse, status_code=status.HTTP_201_CREATED)
def add_food(
    payload: FoodLogCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_food_log(db, current_user.id, payload, logged_via="manual")


@router.put("/foods/{log_id}", response_model=FoodLogResponse)
def edit_food(
    log_id: int,
    payload: FoodLogUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updated = update_food_log(db, current_user.id, log_id, payload)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food log not found.")
    return updated


@router.delete("/foods/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_food(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not delete_food_log(db, current_user.id, log_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food log not found.")
