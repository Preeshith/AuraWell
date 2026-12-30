"""Hydration, sleep, and dashboard analytics API routes."""

from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.auth.security import get_current_user
from backend.db.session import get_db
from backend.models.models import User
from backend.schemas.logs import (
    HydrationLogCreate,
    HydrationLogResponse,
    SleepLogCreate,
    SleepLogResponse,
)
from backend.services.analytics_service import get_dashboard_analytics
from backend.services.hydration_service import (
    create_hydration_log,
    delete_hydration_log,
    list_hydration_logs,
)
from backend.services.sleep_service import (
    create_sleep_log,
    delete_sleep_log,
    list_sleep_logs,
)

router = APIRouter(prefix="/api", tags=["Wellness & Dashboard"])


@router.get("/hydration", response_model=List[HydrationLogResponse])
def get_hydration(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_hydration_logs(db, current_user.id, start_date=start_date, end_date=end_date)


@router.post("/hydration", response_model=HydrationLogResponse, status_code=status.HTTP_201_CREATED)
def add_hydration(
    payload: HydrationLogCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_hydration_log(db, current_user.id, payload)


@router.delete("/hydration/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_hydration(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not delete_hydration_log(db, current_user.id, log_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hydration log not found.")


@router.get("/sleep", response_model=List[SleepLogResponse])
def get_sleep(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_sleep_logs(db, current_user.id, start_date=start_date, end_date=end_date)


@router.post("/sleep", response_model=SleepLogResponse, status_code=status.HTTP_201_CREATED)
def add_sleep(
    payload: SleepLogCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_sleep_log(db, current_user.id, payload)


@router.delete("/sleep/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_sleep(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not delete_sleep_log(db, current_user.id, log_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sleep log not found.")


@router.get("/dashboard")
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_dashboard_analytics(db, current_user.id)
