from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
import models
from database import SessionLocal
from core.security import admin_only

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"]
)


def get_db():
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


@router.get("/dashboard")
def dashboard_analytics(
    db: Session = Depends(get_db),
    user=Depends(admin_only)
):
    total_users = db.query(models.User).count()

    total_products = db.query(models.Product).count()

    total_orders = db.query(models.Order).count()

    total_revenue = db.query(
        func.sum(models.Order.total_price)
    ).scalar()

    return {
        "total_users": total_users,
        "total_products": total_products,
        "total_orders": total_orders,
        "total_revenue": total_revenue or 0
    }