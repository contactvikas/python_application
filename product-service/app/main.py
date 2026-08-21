from dotenv import load_dotenv
load_dotenv()

from typing import Optional
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from . import models, schemas
from .database import engine, get_db
from .auth_client import get_current_user, require_admin

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Product Service", description="Product catalog, search & stock management")


@app.get("/products", response_model=list[schemas.ProductOut])
def list_products(
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.Product)
    if category:
        query = query.filter(models.Product.category == category)
    if search:
        query = query.filter(models.Product.name.ilike(f"%{search}%"))
    return query.all()


@app.get("/products/{product_id}", response_model=schemas.ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


# Admin-only: kotha product create cheyadam (auth-service tho verify avutundi)
@app.post("/products", response_model=schemas.ProductOut, status_code=201)
def create_product(
    product: schemas.ProductCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
):
    new_product = models.Product(**product.model_dump())
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return new_product


@app.put("/products/{product_id}", response_model=schemas.ProductOut)
def update_product(
    product_id: int,
    updates: schemas.ProductUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    for field, value in updates.model_dump(exclude_unset=True).items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return product


@app.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, db: Session = Depends(get_db), admin=Depends(require_admin)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    db.delete(product)
    db.commit()


# ---------- Inter-service endpoints (order-service ivi call chestundi) ----------
@app.post("/internal/check-stock")
def check_stock(request: schemas.StockReduceRequest, db: Session = Depends(get_db)):
    results = []
    all_available = True
    for item in request.items:
        product = db.query(models.Product).filter(models.Product.id == item.product_id).first()
        available = bool(product and product.stock >= item.quantity)
        if not available:
            all_available = False
        results.append({
            "product_id": item.product_id,
            "available": available,
            "price": product.price if product else None,
        })
    return {"all_available": all_available, "items": results}


@app.post("/internal/reduce-stock")
def reduce_stock(request: schemas.StockReduceRequest, db: Session = Depends(get_db)):
    for item in request.items:
        product = db.query(models.Product).filter(models.Product.id == item.product_id).first()
        if not product or product.stock < item.quantity:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for product {item.product_id}")
        product.stock -= item.quantity
    db.commit()
    return {"status": "stock reduced"}


@app.get("/health")
def health_check():
    return {"service": "product-service", "status": "ok"}
