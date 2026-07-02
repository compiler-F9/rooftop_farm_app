"""
SQLAlchemy ORM models.

Tenancy model:
    Owner        -> one farm account (email/password login). All data is scoped to owner_id.
    Shed         -> belongs to exactly one Owner.
    Worker       -> belongs to exactly one Owner, logs in with a PIN, and is assigned
                    to a subset of that owner's sheds via WorkerShedAssignment.
    ShedDailyLog -> one row per shed per day; records which worker (if any) submitted it.
    FeedPurchase -> one row per feed procurement event, scoped to an Owner.
"""

from datetime import date, datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Owner(Base):
    __tablename__ = "owners"

    id = Column(Integer, primary_key=True, index=True)
    farm_name = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    farm_code = Column(String(10), unique=True, nullable=False, index=True)  # shared with workers to log in
    created_at = Column(DateTime, server_default=func.now())

    sheds = relationship("Shed", back_populates="owner", cascade="all, delete-orphan")
    workers = relationship("Worker", back_populates="owner", cascade="all, delete-orphan")
    feed_purchases = relationship("FeedPurchase", back_populates="owner", cascade="all, delete-orphan")


class Shed(Base):
    __tablename__ = "sheds"
    __table_args__ = (UniqueConstraint("owner_id", "name", name="uq_owner_shed_name"),)

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("owners.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(50), nullable=False)  # "Shed 1", "Shed 2", ...
    created_at = Column(DateTime, server_default=func.now())

    owner = relationship("Owner", back_populates="sheds")
    logs = relationship("ShedDailyLog", back_populates="shed", cascade="all, delete-orphan")
    worker_assignments = relationship(
        "WorkerShedAssignment", back_populates="shed", cascade="all, delete-orphan"
    )


class Worker(Base):
    __tablename__ = "workers"
    __table_args__ = (UniqueConstraint("owner_id", "name", name="uq_owner_worker_name"),)

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("owners.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    hashed_pin = Column(String(255), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, server_default=func.now())

    owner = relationship("Owner", back_populates="workers")
    shed_assignments = relationship(
        "WorkerShedAssignment", back_populates="worker", cascade="all, delete-orphan"
    )


class WorkerShedAssignment(Base):
    """Many-to-many: a worker can cover more than one shed, a shed can have more than one worker."""
    __tablename__ = "worker_shed_assignments"
    __table_args__ = (UniqueConstraint("worker_id", "shed_id", name="uq_worker_shed"),)

    id = Column(Integer, primary_key=True, index=True)
    worker_id = Column(Integer, ForeignKey("workers.id", ondelete="CASCADE"), nullable=False)
    shed_id = Column(Integer, ForeignKey("sheds.id", ondelete="CASCADE"), nullable=False)

    worker = relationship("Worker", back_populates="shed_assignments")
    shed = relationship("Shed", back_populates="worker_assignments")


class ShedDailyLog(Base):
    __tablename__ = "shed_daily_logs"
    __table_args__ = (
        UniqueConstraint("shed_id", "log_date", name="uq_shed_log_date"),
        CheckConstraint("eggs_collected >= 0", name="ck_eggs_collected_non_negative"),
        CheckConstraint("damaged_eggs >= 0", name="ck_damaged_eggs_non_negative"),
        CheckConstraint("mortality_count >= 0", name="ck_mortality_non_negative"),
    )

    id = Column(Integer, primary_key=True, index=True)
    shed_id = Column(Integer, ForeignKey("sheds.id", ondelete="CASCADE"), nullable=False)
    log_date = Column(Date, nullable=False, default=date.today, index=True)

    eggs_collected = Column(Integer, nullable=False, default=0)
    damaged_eggs = Column(Integer, nullable=False, default=0)
    mortality_count = Column(Integer, nullable=False, default=0)

    # Who submitted it. Null means the owner logged it directly rather than a worker.
    logged_by_worker_id = Column(
        Integer, ForeignKey("workers.id", ondelete="SET NULL"), nullable=True
    )

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    shed = relationship("Shed", back_populates="logs")
    logged_by_worker = relationship("Worker")


class FeedPurchase(Base):
    __tablename__ = "feed_purchases"
    __table_args__ = (
        CheckConstraint("quantity_kg > 0", name="ck_quantity_positive"),
        CheckConstraint("total_cost >= 0", name="ck_cost_non_negative"),
    )

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("owners.id", ondelete="CASCADE"), nullable=False, index=True)
    purchase_date = Column(Date, nullable=False, default=date.today, index=True)
    feed_type = Column(String(100), nullable=False)
    quantity_kg = Column(Float, nullable=False)
    supplier = Column(String(150), nullable=False)
    total_cost = Column(Float, nullable=False)

    logged_by_worker_id = Column(
        Integer, ForeignKey("workers.id", ondelete="SET NULL"), nullable=True
    )

    created_at = Column(DateTime, server_default=func.now())

    owner = relationship("Owner", back_populates="feed_purchases")
    logged_by_worker = relationship("Worker")
