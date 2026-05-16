from typing import List, Optional
from pydantic import BaseModel

class ProductCreate(BaseModel):
    name_en: str
    name_fr: str
    description_en: str | None = None
    description_fr: str | None = None
    price: float
    stock: int
    image_url: str | None = None
    category_id: int
    
class CartItem(BaseModel):
    product_id: int
    quantity: int
    
class OrderCreate(BaseModel):
    items: List[CartItem]
    
class PaymentCreate(BaseModel):
    order_id: int
    method: str