from dotenv import load_dotenv
load_dotenv()

import os
import stripe
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from . import models, schemas
from .database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Payment Service", description="Handles payments via Stripe (test mode)")

# Free Stripe TEST secret key: stripe.com lo signup chesi, Dashboard -> Developers -> API keys
# -> "Test mode" toggle ON చేసి "Secret key" (sk_test_...) copy cheyandi. Real money touch avvadu.
stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "sk_test_replace_with_your_key")


@app.post("/internal/charge", response_model=schemas.PaymentOut)
def charge(request: schemas.ChargeRequest, db: Session = Depends(get_db)):
    """
    order-service ee endpoint ni call chestundi checkout time lo.
    Stripe TEST mode lo unnappudu, test card tokens vaadandi (real card avasaram ledu):
      tok_visa            -> success
      tok_visa_chargeDeclined -> declined (failure testing ki)
    List: https://docs.stripe.com/testing
    """
    try:
        charge_obj = stripe.Charge.create(
            amount=int(request.amount * 100),  # Stripe paisa/cents lo teesukుంటుంది
            currency="inr",
            source=request.card_token,
            description=f"Order {request.order_reference}",
        )
    except stripe.error.CardError as e:
        # Card decline ayite ikkada 402 pampistam, order-service adi handle chestundi
        raise HTTPException(status_code=402, detail=f"Card declined: {e.user_message}")
    except stripe.error.StripeError as e:
        raise HTTPException(status_code=502, detail=f"Stripe error: {str(e)}")

    payment = models.Payment(
        stripe_charge_id=charge_obj["id"],
        order_reference=request.order_reference,
        amount=request.amount,
        currency="inr",
        status=charge_obj["status"],
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)

    return {
        "payment_id": payment.stripe_charge_id,
        "status": payment.status,
        "amount": payment.amount,
        "currency": payment.currency,
    }


@app.get("/payments/{order_reference}", response_model=list[schemas.PaymentRecord])
def get_payments_for_order(order_reference: str, db: Session = Depends(get_db)):
    return db.query(models.Payment).filter(models.Payment.order_reference == order_reference).all()


@app.get("/health")
def health_check():
    return {"service": "payment-service", "status": "ok"}
