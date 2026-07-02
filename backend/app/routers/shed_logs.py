"""
Routes for creating and reading shed-wise daily logs.

POST /shed-logs behaves as an upsert: submitting the same shed_id + log_date
twice updates that day's counts instead of creating a duplicate row, which
matches how a field worker corrects a mis-entered count.

Access rules:
    - Owner:  can log against any of their own sheds.
    - Worker: can only log against sheds they're assigned to; the log is
              stamped with their worker id for accountability.
"""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import CurrentPrincipal, get_current_principal
from app.database import get_db
from app.models import Shed, ShedDailyLog, Worker
from app.schemas import ShedLogCreate, ShedLogResponse

router = APIRouter(prefix="/shed-logs", tags=["Shed Logs"])


def _assert_shed_access(db: Session, principal: CurrentPrincipal, shed_id: int) -> Shed:
    shed = db.query(Shed).filter(Shed.id == shed_id, Shed.owner_id == principal.owner_id).first()
    if shed is None:
        raise HTTPException(status_code=404, detail=f"Shed {shed_id} not found")

    if principal.type == "worker":
        worker = db.get(Worker, principal.worker_id)
        assigned_ids = {a.shed_id for a in worker.shed_assignments}
        if shed_id not in assigned_ids:
            raise HTTPException(status_code=403, detail="You are not assigned to this shed")

    return shed


@router.post("", response_model=ShedLogResponse, status_code=status.HTTP_201_CREATED)
def create_or_update_shed_log(
    payload: ShedLogCreate,
    principal: CurrentPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
):
    _assert_shed_access(db, principal, payload.shed_id)

    existing = (
        db.query(ShedDailyLog)
        .filter(
            ShedDailyLog.shed_id == payload.shed_id,
            ShedDailyLog.log_date == payload.log_date,
        )
        .first()
    )

    logged_by_worker_id = principal.worker_id if principal.type == "worker" else None

    if existing:
        existing.eggs_collected = payload.eggs_collected
        existing.damaged_eggs = payload.damaged_eggs
        existing.mortality_count = payload.mortality_count
        existing.logged_by_worker_id = logged_by_worker_id
        db.commit()
        db.refresh(existing)
        return existing

    log = ShedDailyLog(**payload.model_dump(), logged_by_worker_id=logged_by_worker_id)
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


@router.get("", response_model=List[ShedLogResponse])
def list_shed_logs(
    shed_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    principal: CurrentPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
):
    query = db.query(ShedDailyLog).join(Shed).filter(Shed.owner_id == principal.owner_id)

    if principal.type == "worker":
        worker = db.get(Worker, principal.worker_id)
        assigned_ids = [a.shed_id for a in worker.shed_assignments]
        query = query.filter(ShedDailyLog.shed_id.in_(assigned_ids))

    if shed_id is not None:
        query = query.filter(ShedDailyLog.shed_id == shed_id)
    if start_date is not None:
        query = query.filter(ShedDailyLog.log_date >= start_date)
    if end_date is not None:
        query = query.filter(ShedDailyLog.log_date <= end_date)

    return query.order_by(ShedDailyLog.log_date.desc()).all()
