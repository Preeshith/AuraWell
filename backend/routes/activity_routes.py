"""Activity tracking API routes."""

from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.auth.security import get_current_user
from backend.db.session import get_db
from backend.models.models import User
from backend.schemas.logs import (
    ActivityLogCreate,
    ActivityLogResponse,
    ActivityLogUpdate,
)
from backend.services.activity_service import (
    create_activity_log,
    delete_activity_log,
    list_activity_logs,
    update_activity_log,
)

router = APIRouter(prefix="/api/activities", tags=["Activities"])


@router.get("", response_model=List[ActivityLogResponse])
def get_activities(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_activity_logs(db, current_user.id, start_date=start_date, end_date=end_date)


@router.post("", response_model=ActivityLogResponse, status_code=status.HTTP_201_CREATED)
def add_activity(
    payload: ActivityLogCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_activity_log(db, current_user.id, payload, logged_via="manual")


@router.put("/{log_id}", response_model=ActivityLogResponse)
def edit_activity(
    log_id: int,
    payload: ActivityLogUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updated = update_activity_log(db, current_user.id, log_id, payload)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity log not found.")
    return updated


@router.delete("/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_activity(
    log_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not delete_activity_log(db, current_user.id, log_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity log not found.")
