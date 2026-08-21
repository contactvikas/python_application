from pydantic import BaseModel
from typing import Optional


class ProductCreate(BaseModel):
    name: str
    description: str = ""
    category: str = "general"
    price: float
    stock: int = 0
    image_url: str = ""


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    stock: Optional[int] = None
    image_url: Optional[str] = None


class ProductOut(BaseModel):
    id: int
    name: str
    description: str
    category: str
    price: float
    stock: int
    image_url: str

    class Config:
        from_attributes = True


# Order-service ikkada nunchi "stock unda?" ani check chesetappudu use chestundi
class StockCheckItem(BaseModel):
    product_id: int
    quantity: int


class StockReduceRequest(BaseModel):
    items: list[StockCheckItem]
