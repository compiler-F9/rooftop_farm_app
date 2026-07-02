"""
Authentication for two principal types sharing one JWT scheme:

    Owner  - full access to their farm (email + password login)
    Worker - PIN login, scoped only to sheds they're assigned to

Every token carries `owner_id` so all data queries can filter by tenant
regardless of whether an owner or a worker is making the request.

Set JWT_SECRET_KEY in production (Render env var) - the default here is
only safe for local development.
"""

import os
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Owner, Worker

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-change-me-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days - field workers shouldn't re-login daily

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# auto_error=False so we can return a clean 401 instead of FastAPI's default message
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/owner/login", auto_error=False)


def hash_secret(secret: str) -> str:
    return pwd_context.hash(secret)


def verify_secret(secret: str, hashed: str) -> bool:
    return pwd_context.verify(secret, hashed)


def generate_farm_code() -> str:
    """Short, human-typeable code workers use to find their farm at login."""
    return secrets.token_hex(3).upper()  # e.g. "A1B2C3"


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    to_encode["exp"] = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def _decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")


class CurrentPrincipal:
    """Resolved identity attached to the request: either an owner or a worker."""

    def __init__(self, owner_id: int, principal_type: str, worker_id: Optional[int] = None):
        self.owner_id = owner_id
        self.type = principal_type  # "owner" | "worker"
        self.worker_id = worker_id


def get_current_principal(
    token: Optional[str] = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> CurrentPrincipal:
    if token is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    payload = _decode_token(token)
    principal_type = payload.get("type")
    owner_id = payload.get("owner_id")

    if principal_type == "owner":
        owner = db.get(Owner, owner_id)
        if owner is None:
            raise HTTPException(status_code=401, detail="Owner account not found")
        return CurrentPrincipal(owner_id=owner.id, principal_type="owner")

    if principal_type == "worker":
        worker_id = int(payload.get("sub"))
        worker = db.get(Worker, worker_id)
        if worker is None or not worker.is_active:
            raise HTTPException(status_code=401, detail="Worker not found or deactivated")
        return CurrentPrincipal(owner_id=owner_id, principal_type="worker", worker_id=worker.id)

    raise HTTPException(status_code=401, detail="Invalid token type")


def require_owner(principal: CurrentPrincipal = Depends(get_current_principal)) -> CurrentPrincipal:
    """Use on routes only the farm owner should reach (worker management, analytics, etc.)."""
    if principal.type != "owner":
        raise HTTPException(status_code=403, detail="Owner access required")
    return principal
