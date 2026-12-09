import json
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

PRODUCTS_FILE = os.environ.get("PRODUCTS_FILE", "../../data/products.json")
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///orders.db")

app = FastAPI(title="Orders service")


def load_products():
    with open(PRODUCTS_FILE, encoding="utf-8") as f:
        return {product["id"]: product for product in json.load(f)}


PRODUCTS = load_products()
class Base(DeclarativeBase):
    pass


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int]
    quantity: Mapped[int]
    total: Mapped[int]
    status: Mapped[str]


engine = create_engine(DATABASE_URL)
Base.metadata.create_all(engine)


@app.get("/health")
def health():
    return {"status": "ok", "service": "orders"}


@app.get("/version")
def version():
    return {"version": "0.1.0"}


@app.get("/products")
def list_products():
    return list(PRODUCTS.values())


@app.get("/products/{product_id}")
def get_product(product_id: int):
    product = PRODUCTS.get(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail=f"no product with id {product_id}")
    return product
class OrderRequest(BaseModel):
    product_id: int
    quantity: int


def as_dict(order):
    return {"id": order.id, "product_id": order.product_id, "quantity": order.quantity,
            "total": order.total, "status": order.status}


@app.post("/orders", status_code=201)
def place_order(request: OrderRequest):
    product = PRODUCTS.get(request.product_id)
    if product is None:
        raise HTTPException(status_code=404, detail=f"no product with id {request.product_id}")
    total = product["price"] * request.quantity

    with Session(engine) as db:
        order = Order(product_id=request.product_id, quantity=request.quantity, total=total, status="new")
        db.add(order)
        db.commit()
        return as_dict(order)


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    with Session(engine) as db:
        order = db.get(Order, order_id)
        if order is None:
            raise HTTPException(status_code=404, detail=f"no order with id {order_id}")
        return as_dict(order)
