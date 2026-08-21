from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from . import models, schemas, clients
from .database import engine, get_db
from .auth_client import get_current_user

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Order Service", description="Cart, checkout & order orchestration")


@app.post("/orders", response_model=schemas.OrderOut, status_code=201)
def create_order(
    order_data: schemas.OrderCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    """
    Idi "orchestration" pattern ki example - ee ONE endpoint,
    3 different services ni coordinate chestundi:
      1. product-service   -> stock undha ani check + price fetch
      2. payment-service   -> Stripe tho charge cheyadam
      3. product-service   -> stock reduce cheyadam (success ayyaka)

    Real production systems lo, step 3 fail aithe "compensating transaction"
    (refund) cheyali - idi "Saga pattern" ani pilustaru. Ikkada simple ga
    exception raise chestunnamu, kani mee students ki idi discuss cheyandi.
    """
    if not order_data.items:
        raise HTTPException(status_code=400, detail="Order must have at least one item")

    # Step 1: prices fetch chesi total calculate cheyadam + product names
    enriched_items = []
    total_amount = 0.0
    for item in order_data.items:
        product = clients.get_product(item.product_id)
        enriched_items.append({
            "product_id": item.product_id,
            "product_name": product["name"],
            "quantity": item.quantity,
            "unit_price": product["price"],
        })
        total_amount += product["price"] * item.quantity

    # Step 2: stock check (product-service ki call)
    stock_check = clients.check_and_reserve_stock(
        [{"product_id": i["product_id"], "quantity": i["quantity"]} for i in enriched_items]
    )
    if not stock_check["all_available"]:
        raise HTTPException(status_code=409, detail="One or more items are out of stock")

    # Step 3: payment charge (payment-service -> Stripe)
    payment_result = clients.charge_payment(
        amount=total_amount,
        card_token=order_data.card_token,
        order_reference=f"user-{user['user_id']}",
    )

    # Step 4: payment success ayyaka stock reduce cheyadam
    clients.reduce_stock(
        [{"product_id": i["product_id"], "quantity": i["quantity"]} for i in enriched_items]
    )

    # Step 5: order DB lo save cheyadam
    new_order = models.Order(
        user_id=user["user_id"],
        status="paid",
        total_amount=total_amount,
        payment_id=payment_result["payment_id"],
    )
    db.add(new_order)
    db.flush()  # id kavali order_items ki

    for i in enriched_items:
        db.add(models.OrderItem(
            order_id=new_order.id,
            product_id=i["product_id"],
            product_name=i["product_name"],
            quantity=i["quantity"],
            unit_price=i["unit_price"],
        ))

    db.commit()
    db.refresh(new_order)
    return new_order


@app.get("/orders", response_model=list[schemas.OrderOut])
def list_my_orders(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    return db.query(models.Order).filter(models.Order.user_id == user["user_id"]).all()


@app.get("/orders/{order_id}", response_model=schemas.OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    order = db.query(models.Order).filter(
        models.Order.id == order_id, models.Order.user_id == user["user_id"]
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@app.get("/health")
def health_check():
    return {"service": "order-service", "status": "ok"}
