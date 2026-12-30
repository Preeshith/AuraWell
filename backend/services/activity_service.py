"""Activity logging service enforcing user ownership."""

from datetime import date
from typing import List, Optional
from sqlalchemy.orm import Session

from backend.models.models import ActivityLog
from backend.schemas.logs import ActivityLogCreate, ActivityLogUpdate


def create_activity_log(
    db: Session,
    user_id: int,
    payload: ActivityLogCreate,
    logged_via: str = "manual",
) -> ActivityLog:
    entry = ActivityLog(
        user_id=user_id,
        log_date=payload.log_date or date.today(),
        activity_type=payload.activity_type,
        activity_name=payload.activity_name.strip(),
        duration_minutes=payload.duration_minutes,
        intensity=payload.intensity,
        notes=payload.notes,
        logged_via=logged_via,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def list_activity_logs(
    db: Session,
    user_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> List[ActivityLog]:
    query = db.query(ActivityLog).filter(ActivityLog.user_id == user_id)
    if start_date:
        query = query.filter(ActivityLog.log_date >= start_date)
    if end_date:
        query = query.filter(ActivityLog.log_date <= end_date)
    return query.order_by(ActivityLog.log_date.desc(), ActivityLog.created_at.desc()).all()


def update_activity_log(
    db: Session,
    user_id: int,
    log_id: int,
    payload: ActivityLogUpdate,
) -> Optional[ActivityLog]:
    entry = db.query(ActivityLog).filter(ActivityLog.id == log_id, ActivityLog.user_id == user_id).first()
    if not entry:
        return None
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(entry, field, value)
    db.commit()
    db.refresh(entry)
    return entry


def delete_activity_log(db: Session, user_id: int, log_id: int) -> bool:
    entry = db.query(ActivityLog).filter(ActivityLog.id == log_id, ActivityLog.user_id == user_id).first()
    if not entry:
        return False
    db.delete(entry)
    db.commit()
    return True
