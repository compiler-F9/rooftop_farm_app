"""
Owner signup/login and worker login.

Flow:
  1. A farm owner signs up once (email + password) and gets a farm_code.
  2. The owner shares that farm_code with field workers (printed, texted, whatever).
  3. A worker opens the app, enters the farm_code, sees a list of worker names
     for that farm (GET /workers/public/{farm_code}), picks theirs, and enters
     their PIN to log in.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import create_access_token, generate_farm_code, hash_secret, verify_secret
from app.database import get_db
from app.models import Owner, Shed, Worker
from app.schemas import OwnerLogin, OwnerSignup, Token, WorkerLogin

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/owner/signup", response_model=Token, status_code=status.HTTP_201_CREATED)
def owner_signup(payload: OwnerSignup, db: Session = Depends(get_db)):
    if db.query(Owner).filter(Owner.email == payload.email).first():
        raise HTTPException(status_code=400, detail="An account with this email already exists")

    farm_code = generate_farm_code()
    while db.query(Owner).filter(Owner.farm_code == farm_code).first():
        farm_code = generate_farm_code()  # guard against the rare collision

    owner = Owner(
        farm_name=payload.farm_name,
        email=payload.email,
        hashed_password=hash_secret(payload.password),
        farm_code=farm_code,
    )
    db.add(owner)
    db.commit()
    db.refresh(owner)

    # Seed the standard three sheds so the owner can start logging immediately.
    for shed_name in ("Shed 1", "Shed 2", "Shed 3"):
        db.add(Shed(owner_id=owner.id, name=shed_name))
    db.commit()

    token = create_access_token({"owner_id": owner.id, "type": "owner", "sub": str(owner.id)})
    return Token(
        access_token=token,
        principal_type="owner",
        farm_name=owner.farm_name,
        farm_code=owner.farm_code,
    )


@router.post("/owner/login", response_model=Token)
def owner_login(payload: OwnerLogin, db: Session = Depends(get_db)):
    owner = db.query(Owner).filter(Owner.email == payload.email).first()
    if owner is None or not verify_secret(payload.password, owner.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"owner_id": owner.id, "type": "owner", "sub": str(owner.id)})
    return Token(
        access_token=token,
        principal_type="owner",
        farm_name=owner.farm_name,
        farm_code=owner.farm_code,
    )


@router.post("/worker/login", response_model=Token)
def worker_login(payload: WorkerLogin, db: Session = Depends(get_db)):
    owner = db.query(Owner).filter(Owner.farm_code == payload.farm_code.upper()).first()
    if owner is None:
        raise HTTPException(status_code=404, detail="Farm code not recognized")

    worker = (
        db.query(Worker)
        .filter(Worker.id == payload.worker_id, Worker.owner_id == owner.id, Worker.is_active.is_(True))
        .first()
    )
    if worker is None or not verify_secret(payload.pin, worker.hashed_pin):
        raise HTTPException(status_code=401, detail="Invalid worker or PIN")

    assigned_shed_ids = [a.shed_id for a in worker.shed_assignments]
    token = create_access_token({"owner_id": owner.id, "type": "worker", "sub": str(worker.id)})
    return Token(
        access_token=token,
        principal_type="worker",
        farm_name=owner.farm_name,
        worker_id=worker.id,
        worker_name=worker.name,
        assigned_shed_ids=assigned_shed_ids,
    )
