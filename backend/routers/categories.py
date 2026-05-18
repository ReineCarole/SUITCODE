from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Category
from core.security import verify_token

router = APIRouter(
    prefix="/categories",
    tags=["Categories"]
)


# DATABASE SESSION
def get_db():
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# CREATE CATEGORY
@router.post("/")
def create_category(
    name: str,
    user=Depends(verify_token),
    db: Session = Depends(get_db)
):

    # OPTIONAL ADMIN CHECK
    if user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    existing = db.query(Category).filter(
        Category.name == name
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Category already exists"
        )

    category = Category(name=name)

    db.add(category)
    db.commit()
    db.refresh(category)

    return {
        "message": "Category created",
        "category": {
            "id": category.id,
            "name": category.name_en
        }
    }


# GET ALL CATEGORIES
@router.get("/")
def get_categories(db: Session = Depends(get_db)):

    categories = db.query(Category).all()

    return categories