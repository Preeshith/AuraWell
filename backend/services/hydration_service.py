"""Hydration logging and calculation service."""

from datetime import date
from typing import List, Optional
from sqlalchemy.orm import Session

from backend.models.models import HydrationLog
from backend.schemas.logs import HydrationLogCreate


def create_hydration_log(db: Session, user_id: int, payload: HydrationLogCreate) -> HydrationLog:
    entry = HydrationLog(
        user_id=user_id,
        log_date=payload.log_date or date.today(),
        amount_ml=payload.amount_ml,
        beverage_type=payload.beverage_type.strip(),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def list_hydration_logs(
    db: Session,
    user_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> List[HydrationLog]:
    query = db.query(HydrationLog).filter(HydrationLog.user_id == user_id)
    if start_date:
        query = query.filter(HydrationLog.log_date >= start_date)
    if end_date:
        query = query.filter(HydrationLog.log_date <= end_date)
    return query.order_by(HydrationLog.log_date.desc(), HydrationLog.created_at.desc()).all()


def get_daily_hydration_total(db: Session, user_id: int, target_date: Optional[date] = None) -> int:
    day = target_date or date.today()
    logs = db.query(HydrationLog).filter(HydrationLog.user_id == user_id, HydrationLog.log_date == day).all()
    return sum(item.amount_ml for item in logs)


def delete_hydration_log(db: Session, user_id: int, log_id: int) -> bool:
    entry = db.query(HydrationLog).filter(HydrationLog.id == log_id, HydrationLog.user_id == user_id).first()
    if not entry:
        return False
    db.delete(entry)
    db.commit()
    return True
