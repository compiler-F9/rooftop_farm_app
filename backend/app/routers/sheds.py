"""Read-only shed listing, scoped by principal so the frontend can build its tabs dynamically."""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import CurrentPrincipal, get_current_principal
from app.database import get_db
from app.models import Shed, Worker
from app.schemas import ShedResponse

router = APIRouter(prefix="/sheds", tags=["Sheds"])


@router.get("", response_model=List[ShedResponse])
def list_sheds(
    principal: CurrentPrincipal = Depends(get_current_principal), db: Session = Depends(get_db)
):
    query = db.query(Shed).filter(Shed.owner_id == principal.owner_id)

    if principal.type == "worker":
        worker = db.get(Worker, principal.worker_id)
        assigned_ids = [a.shed_id for a in worker.shed_assignments]
        query = query.filter(Shed.id.in_(assigned_ids))

    return query.order_by(Shed.name).all()
