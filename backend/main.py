from fastapi import FastAPI
from database import engine
from routers import auth, products, orders, payments
import models

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title ="SUITCODE API")

app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(products.router, prefix="/products", tags=["Products"])
app.include_router(orders.router, prefix="/orders", tags=["Orders"])

app.include_router(payments.router, prefix="/payments", tags=["Payments"]
)

@app.get("/")
def root():
    return {
        "message": "SUITCODE API is running"
    }