from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal
import models
from schemas import OrderCreate
from core.security import verify_token

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# CREATE ORDER (checkout)
@router.post("/")
def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    user=Depends(verify_token)
):
    total_price = 0

    new_order = models.Order(
        user_id=user["user_id"],
        total_price=0
    )

    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    for item in order_data.items:
        product = db.query(models.Product).filter(models.Product.id == item.product_id).first()

        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        if product.stock < item.quantity:
            raise HTTPException(status_code=400, detail="Not enough stock")

        total_price += product.price * item.quantity

        order_item = models.OrderItem(
            order_id=new_order.id,
            product_id=product.id,
            quantity=item.quantity,
            price=product.price
        )

        product.stock -= item.quantity

        db.add(order_item)

    new_order.total_price = total_price
    db.commit()

    return {
        "message": "Order created",
        "order_id": new_order.id,
        "total": total_price
    }


# GET MY ORDERS
@router.get("/my-orders")
def get_my_orders(
    db: Session = Depends(get_db),
    user=Depends(verify_token)
):
    orders = db.query(models.Order).filter(models.Order.user_id == user["user_id"]).all()
    result = []

    for order in orders:

        order_items = []

        for item in order.items:

            order_items.append({
                "product_id": item.product_id,
                "product_name": item.product.name_en,
                "quantity": item.quantity,
                "price": item.price
            })

        result.append({
            "order_id": order.id,
            "total_price": order.total_price,
            "status": order.status,
            "created_at": order.created_at,
            "items": order_items
        })

    return result


# GET ALL ORDERS (ADMIN ONLY later)
@router.get("/")
def get_all_orders(db: Session = Depends(get_db)):
    return db.query(models.Order).all()