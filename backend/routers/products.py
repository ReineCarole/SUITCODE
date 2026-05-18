from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import SessionLocal
from typing import Optional
from sqlalchemy import or_  
import models
from schemas import ProductCreate
from core.security import verify_token, admin_only

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# CREATE PRODUCT (ADMIN ONLY)
@router.post("/")
def create_product(
    product: ProductCreate,
    db: Session = Depends(get_db),
    user=Depends(admin_only)
):
    new_product = models.Product(**product.dict())

    db.add(new_product)
    db.commit()
    db.refresh(new_product)

    return {"message": "Product created", "product": new_product}


# GET ALL PRODUCTS (PUBLIC)
@router.get("/")
def get_products(
    search: Optional[str] = None,
    category_id: Optional[int] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    sort_by: Optional[str] = None,
    skip: int = 0,
    limit: int = Query(10, le=100),
    db: Session = Depends(get_db)
):

    query = db.query(models.Product)

    # SEARCH
    if search:
        query = query.filter(
            or_(
                models.Product.name_en.ilike(f"%{search}%"),
                models.Product.name_fr.ilike(f"%{search}%")
            )
        )

    # FILTER CATEGORY
    if category_id:
        query = query.filter(
            models.Product.category_id == category_id
        )

    # MIN PRICE
    if min_price is not None:
        query = query.filter(
            models.Product.price >= min_price
        )

    # MAX PRICE
    if max_price is not None:
        query = query.filter(
            models.Product.price <= max_price
        )

    # SORTING
    if sort_by == "price_asc":
        query = query.order_by(models.Product.price.asc())

    elif sort_by == "price_desc":
        query = query.order_by(models.Product.price.desc())

    elif sort_by == "newest":
        query = query.order_by(models.Product.created_at.desc())

    products = query.offset(skip).limit(limit).all()

    return products

# 👀 GET ONE PRODUCT
@router.get("/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


# ✏️ UPDATE PRODUCT (ADMIN ONLY)
@router.put("/{product_id}")
def update_product(
    product_id: int,
    updated: ProductCreate,
    db: Session = Depends(get_db),
    user=Depends(admin_only)
):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    for key, value in updated.dict().items():
        setattr(product, key, value)

    db.commit()
    return {"message": "Product updated"}


# ❌ DELETE PRODUCT (ADMIN ONLY)
@router.delete("/{product_id}")
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    user=Depends(admin_only)
):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    db.delete(product)
    db.commit()

    return {"message": "Product deleted"}