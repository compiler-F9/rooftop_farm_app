"""
Worker management (owner-only) plus a public, minimal-info listing used by
the worker login screen to populate the "who are you" picker.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import CurrentPrincipal, hash_secret, require_owner
from app.database import get_db
from app.models import Owner, Shed, Worker, WorkerShedAssignment
from app.schemas import WorkerCreate, WorkerPublicName, WorkerResponse, WorkerShedUpdate

router = APIRouter(prefix="/workers", tags=["Workers"])


def _to_response(worker: Worker) -> WorkerResponse:
    return WorkerResponse(
        id=worker.id,
        name=worker.name,
        is_active=worker.is_active,
        assigned_shed_ids=[a.shed_id for a in worker.shed_assignments],
    )


@router.get("/public/{farm_code}", response_model=List[WorkerPublicName])
def list_workers_for_login(farm_code: str, db: Session = Depends(get_db)):
    """Unauthenticated: only exposes id + name, used to populate the worker login picker."""
    owner = db.query(Owner).filter(Owner.farm_code == farm_code.upper()).first()
    if owner is None:
        raise HTTPException(status_code=404, detail="Farm code not recognized")
    return (
        db.query(Worker)
        .filter(Worker.owner_id == owner.id, Worker.is_active.is_(True))
        .order_by(Worker.name)
        .all()
    )


@router.get("", response_model=List[WorkerResponse])
def list_workers(
    principal: CurrentPrincipal = Depends(require_owner), db: Session = Depends(get_db)
):
    workers = db.query(Worker).filter(Worker.owner_id == principal.owner_id).order_by(Worker.name).all()
    return [_to_response(w) for w in workers]


@router.post("", response_model=WorkerResponse, status_code=status.HTTP_201_CREATED)
def create_worker(
    payload: WorkerCreate,
    principal: CurrentPrincipal = Depends(require_owner),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(Worker)
        .filter(Worker.owner_id == principal.owner_id, Worker.name == payload.name)
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="A worker with this name already exists")

    worker = Worker(
        owner_id=principal.owner_id,
        name=payload.name,
        hashed_pin=hash_secret(payload.pin),
        is_active=True,
    )
    db.add(worker)
    db.commit()
    db.refresh(worker)

    _sync_shed_assignments(db, worker, payload.shed_ids, principal.owner_id)
    db.refresh(worker)
    return _to_response(worker)


@router.put("/{worker_id}/sheds", response_model=WorkerResponse)
def update_worker_sheds(
    worker_id: int,
    payload: WorkerShedUpdate,
    principal: CurrentPrincipal = Depends(require_owner),
    db: Session = Depends(get_db),
):
    worker = (
        db.query(Worker)
        .filter(Worker.id == worker_id, Worker.owner_id == principal.owner_id)
        .first()
    )
    if worker is None:
        raise HTTPException(status_code=404, detail="Worker not found")

    _sync_shed_assignments(db, worker, payload.shed_ids, principal.owner_id, replace=True)
    db.refresh(worker)
    return _to_response(worker)


@router.delete("/{worker_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_worker(
    worker_id: int,
    principal: CurrentPrincipal = Depends(require_owner),
    db: Session = Depends(get_db),
):
    """Soft-delete: deactivates rather than removes, so historical logs keep their attribution."""
    worker = (
        db.query(Worker)
        .filter(Worker.id == worker_id, Worker.owner_id == principal.owner_id)
        .first()
    )
    if worker is None:
        raise HTTPException(status_code=404, detail="Worker not found")
    worker.is_active = False
    db.commit()


def _sync_shed_assignments(
    db: Session, worker: Worker, shed_ids: List[int], owner_id: int, replace: bool = False
) -> None:
    if replace:
        db.query(WorkerShedAssignment).filter(WorkerShedAssignment.worker_id == worker.id).delete()

    valid_shed_ids = {
        s.id for s in db.query(Shed.id).filter(Shed.owner_id == owner_id, Shed.id.in_(shed_ids)).all()
    }
    for shed_id in valid_shed_ids:
        db.add(WorkerShedAssignment(worker_id=worker.id, shed_id=shed_id))
    db.commit()
