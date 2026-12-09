import json
import logging
import os

import httpx
from fastapi import FastAPI, HTTPException
from pricing import order_total
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel, Field
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

PRODUCTS_FILE = os.environ.get("PRODUCTS_FILE", "../../data/products.json")
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///orders.db")
PAYMENTS_URL = os.environ.get("PAYMENTS_URL", "http://localhost:8001")
PAYMENTS_API_KEY = os.environ.get("PAYMENTS_API_KEY", "")
class JsonFormatter(logging.Formatter):
    """Writes each log record as one line of JSON."""

    def format(self, record):
        entry = {"time": self.formatTime(record), "level": record.levelname,
                 "logger": record.name, "message": record.getMessage()}
        entry.update(getattr(record, "fields", {}))
        return json.dumps(entry)


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger = logging.getLogger("orders")
logger.addHandler(handler)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

app = FastAPI(title="Orders service")
Instrumentator().instrument(app).expose(app)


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
    quantity: int = Field(gt=0)
    card_number: str


def as_dict(order):
    return {"id": order.id, "product_id": order.product_id, "quantity": order.quantity,
            "total": order.total, "status": order.status}


def charge(order_id, amount, card_number):
    """Ask the payments service to charge the customer."""
    try:
        r = httpx.post(f"{PAYMENTS_URL}/payments", timeout=5,
                       headers={"X-API-Key": PAYMENTS_API_KEY},
                       json={"order_id": order_id, "amount": amount, "card_number": card_number})
    except httpx.HTTPError as e:
        logger.error("payments unreachable", extra={"fields": {"url": PAYMENTS_URL, "error": str(e)}})
        raise HTTPException(status_code=502, detail="payments service unreachable")
    if r.status_code != 200:
        logger.error("payments error", extra={"fields": {"status": r.status_code, "answer": r.text}})
        raise HTTPException(status_code=502, detail=f"payments service said {r.status_code}")
    return r.json()
@app.post("/orders", status_code=201)
def place_order(request: OrderRequest):
    product = PRODUCTS.get(request.product_id)
    if product is None:
        raise HTTPException(status_code=404, detail=f"no product with id {request.product_id}")
    total = order_total(product["price"], request.quantity)

    with Session(engine) as db:
        order = Order(product_id=request.product_id, quantity=request.quantity, total=total, status="new")
        db.add(order)
        db.commit()
        payment = charge(order.id, total, request.card_number)
        order.status = "paid" if payment["status"] == "approved" else "payment declined"
        level = logging.INFO if order.status == "paid" else logging.WARNING
        logger.log(level, "order placed", extra={"fields": {
            "order_id": order.id, "product_id": request.product_id,
            "quantity": request.quantity, "total": total, "status": order.status}})
        db.commit()
        return as_dict(order)


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    with Session(engine) as db:
        order = db.get(Order, order_id)
        if order is None:
            raise HTTPException(status_code=404, detail=f"no order with id {order_id}")
        return as_dict(order)
