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


# SIMULATED PAYMENT
@router.post("/pay")
def simulate_payment(
    payment_data: PaymentCreate,
    db: Session = Depends(get_db),
    user=Depends(verify_token)
):

    # FIND ORDER
    order = db.query(models.Order).filter(
        models.Order.id == payment_data.order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    # CHECK OWNER
    if order.user_id != user["user_id"]:
        raise HTTPException(
            status_code=403,
            detail="Not your order"
        )

    # PREVENT DOUBLE PAYMENT
    if order.payment_status == "paid":
        raise HTTPException(
            status_code=400,
            detail="Order already paid"
        )

    # ALLOWED METHODS
    allowed_methods = [
        "momo",
        "om",
        "card"
    ]

    if payment_data.method.lower() not in allowed_methods:
        raise HTTPException(
            status_code=400,
            detail="Invalid payment method"
        )

    # GENERATE TRANSACTION REF
    transaction_ref = str(uuid.uuid4())

    # CREATE PAYMENT
    payment = models.Payment(
        order_id=order.id,
        method=payment_data.method.lower(),
        amount=order.total_price,
        status="success",
        transaction_ref=transaction_ref
    )

    db.add(payment)

    # UPDATE ORDER STATUS
    order.payment_status = "paid"
    order.status = "confirmed"

    db.commit()

    return {
        "message": "Payment successful",
        "payment_method": payment.method,
        "transaction_ref": transaction_ref,
        "amount": order.total_price,
        "order_status": order.status,
        "payment_status": order.payment_status
    }