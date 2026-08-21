import os
import httpx
from fastapi import HTTPException

PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://localhost:8002")
PAYMENT_SERVICE_URL = os.getenv("PAYMENT_SERVICE_URL", "http://localhost:8004")


def get_product(product_id: int) -> dict:
    resp = httpx.get(f"{PRODUCT_SERVICE_URL}/products/{product_id}", timeout=5.0)
    if resp.status_code != 200:
        raise HTTPException(status_code=404, detail=f"Product {product_id} not found")
    return resp.json()


def check_and_reserve_stock(items: list[dict]) -> dict:
    """items = [{"product_id": 1, "quantity": 2}, ...] - stock unda ani check chestundi"""
    resp = httpx.post(f"{PRODUCT_SERVICE_URL}/internal/check-stock", json={"items": items}, timeout=5.0)
    resp.raise_for_status()
    return resp.json()


def reduce_stock(items: list[dict]):
    resp = httpx.post(f"{PRODUCT_SERVICE_URL}/internal/reduce-stock", json={"items": items}, timeout=5.0)
    if resp.status_code != 200:
        raise HTTPException(status_code=400, detail="Could not reduce stock")


def charge_payment(amount: float, card_token: str, order_reference: str) -> dict:
    """payment-service ni call chesi Stripe ద్వారా charge cheయిస్తుంది"""
    resp = httpx.post(
        f"{PAYMENT_SERVICE_URL}/internal/charge",
        json={"amount": amount, "card_token": card_token, "order_reference": order_reference},
        timeout=15.0,
    )
    if resp.status_code != 200:
        raise HTTPException(status_code=402, detail=resp.json().get("detail", "Payment failed"))
    return resp.json()
