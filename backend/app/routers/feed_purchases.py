"""Routes for recording feed procurement events, scoped to the authenticated farm."""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth import CurrentPrincipal, get_current_principal
from app.database import get_db
from app.models import FeedPurchase
from app.schemas import FeedPurchaseCreate, FeedPurchaseResponse

router = APIRouter(prefix="/feed-purchases", tags=["Feed Purchases"])


@router.post("", response_model=FeedPurchaseResponse, status_code=status.HTTP_201_CREATED)
def create_feed_purchase(
    payload: FeedPurchaseCreate,
    principal: CurrentPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
):
    logged_by_worker_id = principal.worker_id if principal.type == "worker" else None
    purchase = FeedPurchase(
        **payload.model_dump(),
        owner_id=principal.owner_id,
        logged_by_worker_id=logged_by_worker_id,
    )
    db.add(purchase)
    db.commit()
    db.refresh(purchase)
    return purchase


@router.get("", response_model=List[FeedPurchaseResponse])
def list_feed_purchases(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    principal: CurrentPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_db),
):
    query = db.query(FeedPurchase).filter(FeedPurchase.owner_id == principal.owner_id)
    if start_date is not None:
        query = query.filter(FeedPurchase.purchase_date >= start_date)
    if end_date is not None:
        query = query.filter(FeedPurchase.purchase_date <= end_date)

    return query.order_by(FeedPurchase.purchase_date.desc()).all()
