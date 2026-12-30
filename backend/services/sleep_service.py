"""Sleep logging and calculation service."""

from datetime import date
from typing import List, Optional
from sqlalchemy.orm import Session

from backend.models.models import SleepLog
from backend.schemas.logs import SleepLogCreate


def create_sleep_log(db: Session, user_id: int, payload: SleepLogCreate) -> SleepLog:
    entry = SleepLog(
        user_id=user_id,
        log_date=payload.log_date or date.today(),
        duration_hours=round(payload.duration_hours, 2),
        quality=payload.quality,
        bedtime=payload.bedtime,
        wake_time=payload.wake_time,
        notes=payload.notes,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def list_sleep_logs(
    db: Session,
    user_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> List[SleepLog]:
    query = db.query(SleepLog).filter(SleepLog.user_id == user_id)
    if start_date:
        query = query.filter(SleepLog.log_date >= start_date)
    if end_date:
        query = query.filter(SleepLog.log_date <= end_date)
    return query.order_by(SleepLog.log_date.desc(), SleepLog.created_at.desc()).all()


def delete_sleep_log(db: Session, user_id: int, log_id: int) -> bool:
    entry = db.query(SleepLog).filter(SleepLog.id == log_id, SleepLog.user_id == user_id).first()
    if not entry:
        return False
    db.delete(entry)
    db.commit()
    return True
