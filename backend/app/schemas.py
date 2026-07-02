"""
Pydantic schemas used for request validation and response serialization.
"""

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field, EmailStr, ConfigDict


# ---------------------------------------------------------------------------
# Auth: Owner
# ---------------------------------------------------------------------------

class OwnerSignup(BaseModel):
    farm_name: str = Field(..., max_length=150, examples=["Green Valley Poultry"])
    email: EmailStr
    password: str = Field(..., min_length=8)


class OwnerLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    principal_type: str  # "owner" | "worker"
    farm_name: str
    farm_code: Optional[str] = None          # returned to owners, so they can share it with workers
    worker_id: Optional[int] = None
    worker_name: Optional[str] = None
    assigned_shed_ids: Optional[List[int]] = None  # returned to workers


# ---------------------------------------------------------------------------
# Auth: Worker
# ---------------------------------------------------------------------------

class WorkerLogin(BaseModel):
    farm_code: str = Field(..., max_length=10)
    worker_id: int
    pin: str = Field(..., min_length=4, max_length=6)


class WorkerPublicName(BaseModel):
    """Minimal info shown on the worker login picker - no PINs or emails exposed."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


# ---------------------------------------------------------------------------
# Worker management (owner-only)
# ---------------------------------------------------------------------------

class WorkerCreate(BaseModel):
    name: str = Field(..., max_length=100)
    pin: str = Field(..., min_length=4, max_length=6, pattern=r"^\d+$")
    shed_ids: List[int] = Field(default_factory=list)


class WorkerShedUpdate(BaseModel):
    shed_ids: List[int]


class WorkerResponse(BaseModel):
    id: int
    name: str
    is_active: bool
    assigned_shed_ids: List[int]


# ---------------------------------------------------------------------------
# Shed
# ---------------------------------------------------------------------------

class ShedResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


# ---------------------------------------------------------------------------
# Shed Daily Log
# ---------------------------------------------------------------------------

class ShedLogCreate(BaseModel):
    shed_id: int = Field(..., gt=0)
    log_date: date = Field(default_factory=date.today)
    eggs_collected: int = Field(..., ge=0)
    damaged_eggs: int = Field(..., ge=0)
    mortality_count: int = Field(..., ge=0)


class ShedLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shed_id: int
    log_date: date
    eggs_collected: int
    damaged_eggs: int
    mortality_count: int
    logged_by_worker_id: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Feed Purchase
# ---------------------------------------------------------------------------

class FeedPurchaseCreate(BaseModel):
    purchase_date: date = Field(default_factory=date.today)
    feed_type: str = Field(..., max_length=100, examples=["Layer Mash"])
    quantity_kg: float = Field(..., gt=0)
    supplier: str = Field(..., max_length=150)
    total_cost: float = Field(..., ge=0)


class FeedPurchaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    purchase_date: date
    feed_type: str
    quantity_kg: float
    supplier: str
    total_cost: float
    logged_by_worker_id: Optional[int] = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------

class ShedEggBreakdown(BaseModel):
    shed_id: int
    shed_name: str
    eggs_collected: int
    damaged_eggs: int
    mortality_count: int


class CostPerEggAnalytics(BaseModel):
    start_date: date
    end_date: date
    total_expenses: float
    total_eggs_collected: int
    total_damaged_eggs: int
    total_mortality: int
    cost_per_egg: Optional[float]  # None when zero eggs collected, to avoid div-by-zero
    shed_breakdown: List[ShedEggBreakdown]
