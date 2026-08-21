from pydantic import BaseModel
from datetime import datetime


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int


class OrderCreate(BaseModel):
    items: list[OrderItemCreate]
    card_token: str  # frontend nunchi Stripe token vastundi (e.g. "tok_visa" test token)


class OrderItemOut(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    unit_price: float

    class Config:
        from_attributes = True


class OrderOut(BaseModel):
    id: int
    status: str
    total_amount: float
    payment_id: str | None
    created_at: datetime
    items: list[OrderItemOut]

    class Config:
        from_attributes = True
