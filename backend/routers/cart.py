from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from database import SessionLocal
from models import CartItem, Product, Order, OrderItem
from core.security import verify_token

router = APIRouter(
    prefix="/cart",
    tags=["Cart"]
)


# DATABASE SESSION
def get_db():
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# ADD TO CART
@router.post("/add")
def add_to_cart(
    product_id: int,
    quantity: int,
    user=Depends(verify_token),
    db: Session = Depends(get_db)
):
    try:

        # VALIDATE QUANTITY
        if quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="Quantity must be greater than 0"
            )

        # FIND PRODUCT
        product = db.query(Product).filter(
            Product.id == product_id
        ).first()

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        # CHECK STOCK
        if quantity > product.stock:
            raise HTTPException(
                status_code=400,
                detail=f"Only {product.stock} items available in stock"
            )

        # CHECK EXISTING CART ITEM
        existing_item = db.query(CartItem).filter(
            CartItem.user_id == user["user_id"],
            CartItem.product_id == product_id
        ).first()

        if existing_item:

            new_quantity = existing_item.quantity + quantity

            # CHECK TOTAL QUANTITY AGAINST STOCK
            if new_quantity > product.stock:
                raise HTTPException(
                    status_code=400,
                    detail=f"Cart quantity exceeds available stock ({product.stock})"
                )

            existing_item.quantity = new_quantity

        else:

            cart_item = CartItem(
                user_id=user["user_id"],
                product_id=product_id,
                quantity=quantity
            )

            db.add(cart_item)

        db.commit()

        return {
            "message": "Product added to cart",
            "product_id": product.id,
            "product_name": product.name_en,
            "quantity_added": quantity,
            "available_stock": product.stock
        }

    except HTTPException as e:
        db.rollback()
        raise e

    except Exception as e:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(e)}"
        )


# VIEW CART
@router.get("/")
def view_cart(
    user=Depends(verify_token),
    db: Session = Depends(get_db)
):
    items = db.query(CartItem).filter(
        CartItem.user_id == user["user_id"]
    ).all()

    cart_data = []

    total = 0

    for item in items:
        subtotal = item.quantity * item.product.price

        total += subtotal

        cart_data.append({
            "cart_item_id": item.id,
            "product": item.product.name_en,
            "quantity": item.quantity,
            "price": item.product.price,
            "subtotal": subtotal
        })

    return {
        "items": cart_data,
        "cart_total": total
    }


# REMOVE ITEM
@router.delete("/remove/{cart_item_id}")
def remove_from_cart(
    cart_item_id: int,
    user=Depends(verify_token),
    db: Session = Depends(get_db)
):
    item = db.query(CartItem).filter(
        CartItem.id == cart_item_id,
        CartItem.user_id == user["user_id"]
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    db.delete(item)

    db.commit()

    return {
        "message": "Item removed from cart"
    }


# CHECKOUT CART
@router.post("/checkout")
def checkout_cart(
    user=Depends(verify_token),
    db: Session = Depends(get_db)
):
    try:
        # GET USER CART
        cart_items = db.query(CartItem).filter(
            CartItem.user_id == user["user_id"]
        ).all()

        if not cart_items:
            raise HTTPException(
                status_code=400,
                detail="Cart is empty"
            )

        total_amount = 0

        # CHECK STOCK BEFORE CREATING ORDER
        for item in cart_items:

            if item.quantity <= 0:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid quantity for {item.product.name_en}"
                )

            if item.quantity > item.product.stock:
                raise HTTPException(
                    status_code=400,
                    detail=f"Not enough stock for {item.product.name_en}"
                )

        # CREATE ORDER
        order = Order(
            user_id=user["user_id"],
            total_price=0,
            status="pending"
        )

        db.add(order)
        db.commit()
        db.refresh(order)

        # PROCESS ORDER ITEMS
        for item in cart_items:

            subtotal = item.quantity * item.product.price

            total_amount += subtotal

            # CREATE ORDER ITEM
            order_item = OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                price=item.product.price
            )

            db.add(order_item)

            # REDUCE STOCK
            item.product.stock -= item.quantity

            # REMOVE FROM CART
            db.delete(item)

        # UPDATE TOTAL PRICE
        order.total_price = total_amount

        db.commit()

        return {
            "message": "Checkout successful",
            "order_id": order.id,
            "total_amount": total_amount,
            "status": order.status
        }

    except HTTPException as e:
        db.rollback()
        raise e

    except SQLAlchemyError as e:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Database error: {str(e)}"
        )

    except Exception as e:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(e)}"
        )