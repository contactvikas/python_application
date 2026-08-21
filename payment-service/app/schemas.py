from pydantic import BaseModel
from datetime import datetime


class ChargeRequest(BaseModel):
    amount: float          # rupees lo
    card_token: str        # Stripe test token, e.g. "tok_visa" (frontend/Stripe.js nunchi vastundi)
    order_reference: str


class PaymentOut(BaseModel):
    payment_id: str
    status: str
    amount: float
    currency: str


class PaymentRecord(BaseModel):
    id: int
    stripe_charge_id: str
    order_reference: str
    amount: float
    currency: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
