from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func
from .database import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    stripe_charge_id = Column(String, unique=True, nullable=False)
    order_reference = Column(String, index=True, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="inr")
    status = Column(String, default="succeeded")  # succeeded / failed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
