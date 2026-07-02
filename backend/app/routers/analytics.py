"""
Analytics route: average Cost per Egg over a date range, scoped to the
authenticated farm owner only (financial data is not exposed to workers).

    cost_per_egg = total_feed_expenses / total_eggs_collected

Both totals are computed with single GROUP BY / aggregate SQL queries
(no Python-side loops over rows), so the cost stays O(1) round-trips
regardless of how many logs or purchases fall in the range.
"""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import CurrentPrincipal, require_owner
from app.database import get_db
from app.models import Shed, ShedDailyLog, FeedPurchase
from app.schemas import CostPerEggAnalytics, ShedEggBreakdown

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/cost-per-egg", response_model=CostPerEggAnalytics)
def get_cost_per_egg(
    start_date: date = Query(..., description="Inclusive range start"),
    end_date: date = Query(..., description="Inclusive range end"),
    principal: CurrentPrincipal = Depends(require_owner),
    db: Session = Depends(get_db),
):
    if start_date > end_date:
        raise HTTPException(status_code=400, detail="start_date must be <= end_date")

    # --- Aggregate 1: per-shed egg/damage/mortality totals in a single query ---
    shed_rows = (
        db.query(
            Shed.id.label("shed_id"),
            Shed.name.label("shed_name"),
            func.coalesce(func.sum(ShedDailyLog.eggs_collected), 0).label("eggs_collected"),
            func.coalesce(func.sum(ShedDailyLog.damaged_eggs), 0).label("damaged_eggs"),
            func.coalesce(func.sum(ShedDailyLog.mortality_count), 0).label("mortality_count"),
        )
        .outerjoin(
            ShedDailyLog,
            (ShedDailyLog.shed_id == Shed.id)
            & (ShedDailyLog.log_date >= start_date)
            & (ShedDailyLog.log_date <= end_date),
        )
        .filter(Shed.owner_id == principal.owner_id)
        .group_by(Shed.id, Shed.name)
        .order_by(Shed.name)
        .all()
    )

    shed_breakdown = [
        ShedEggBreakdown(
            shed_id=row.shed_id,
            shed_name=row.shed_name,
            eggs_collected=row.eggs_collected,
            damaged_eggs=row.damaged_eggs,
            mortality_count=row.mortality_count,
        )
        for row in shed_rows
    ]

    total_eggs_collected = sum(r.eggs_collected for r in shed_breakdown)
    total_damaged_eggs = sum(r.damaged_eggs for r in shed_breakdown)
    total_mortality = sum(r.mortality_count for r in shed_breakdown)

    # --- Aggregate 2: total feed expenses in a single scalar query ---
    total_expenses: Optional[float] = (
        db.query(func.coalesce(func.sum(FeedPurchase.total_cost), 0.0))
        .filter(
            FeedPurchase.owner_id == principal.owner_id,
            FeedPurchase.purchase_date >= start_date,
            FeedPurchase.purchase_date <= end_date,
        )
        .scalar()
    )
    total_expenses = float(total_expenses or 0.0)

    cost_per_egg = (
        round(total_expenses / total_eggs_collected, 4)
        if total_eggs_collected > 0
        else None
    )

    return CostPerEggAnalytics(
        start_date=start_date,
        end_date=end_date,
        total_expenses=round(total_expenses, 2),
        total_eggs_collected=total_eggs_collected,
        total_damaged_eggs=total_damaged_eggs,
        total_mortality=total_mortality,
        cost_per_egg=cost_per_egg,
        shed_breakdown=shed_breakdown,
    )
