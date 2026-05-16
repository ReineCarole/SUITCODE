from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal
from core.security import verify_token
from schemas import PaymentCreate
import models
import uuid

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# 💳 SIMULATED PAYMENT
@router.post("/pay")
def simulate_payment(
    payment_data: PaymentCreate,
    db: Session = Depends(get_db),
    user=Depends(verify_token)
):

    # Find order
    order = db.query(models.Order).filter(
        models.Order.id == payment_data.order_id
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    # Ensure user owns order
    if order.user_id != user["user_id"]:
        raise HTTPException(status_code=403, detail="Not your order")

    # Prevent double payment
    if order.status == "paid":
        raise HTTPException(status_code=400, detail="Order already paid")

    # Allowed methods
    allowed_methods = ["momo", "om", "card"]

    if payment_data.method.lower() not in allowed_methods:
        raise HTTPException(
            status_code=400,
            detail="Invalid payment method"
        )

    # Generate fake transaction reference
    transaction_ref = str(uuid.uuid4())

    # Create payment
    payment = models.Payment(
        order_id=order.id,
        method=payment_data.method.lower(),
        amount=order.total_price,
        status="success",
        transaction_ref=transaction_ref
    )

    db.add(payment)

    # Mark order as paid
    order.status = "paid"

    db.commit()

    return {
        "message": "Payment successful",
        "payment_method": payment.method,
        "transaction_ref": transaction_ref,
        "amount": order.total_price
    }