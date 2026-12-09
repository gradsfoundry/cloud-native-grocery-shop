import json
import logging
import os
import time

import httpx
import jwt
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pricing import order_total
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

PRODUCTS_FILE = os.environ.get("PRODUCTS_FILE", "../../data/products.json")
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///orders.db")
PAYMENTS_URL = os.environ.get("PAYMENTS_URL", "http://localhost:8001")
ORDERS_CLIENT_SECRET = os.environ.get("ORDERS_CLIENT_SECRET", "")
TOKEN_URL = os.environ.get("TOKEN_URL", "http://localhost:8080/realms/shop/protocol/openid-connect/token")
AUTH_ISSUER = os.environ.get("AUTH_ISSUER", "http://localhost:8080/realms/shop")
AUTH_JWKS_URL = os.environ.get("AUTH_JWKS_URL", AUTH_ISSUER + "/protocol/openid-connect/certs")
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
WEB_ORIGIN = os.environ.get("WEB_ORIGIN", "http://localhost:3000")
app.add_middleware(CORSMiddleware, allow_origins=[WEB_ORIGIN], allow_methods=["*"], allow_headers=["*"])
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
    customer: Mapped[str]


engine = create_engine(DATABASE_URL)
Base.metadata.create_all(engine)


class User(BaseModel):
    username: str


keycloak_keys = jwt.PyJWKClient(AUTH_JWKS_URL)


def current_user(authorization: str = Header(default="")):
    """Read the token from the Authorization header, and check it."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="sign in first: no token")
    token = authorization.removeprefix("Bearer ")
    try:
        key = keycloak_keys.get_signing_key_from_jwt(token)
        claims = jwt.decode(token, key.key, algorithms=["RS256"], issuer=AUTH_ISSUER,
                            options={"verify_aud": False})
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="token expired: sign in again")
    except jwt.PyJWTError as e:
        raise HTTPException(status_code=401, detail=f"invalid token: {e}")
    return User(username=claims["preferred_username"])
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
            "total": order.total, "status": order.status, "customer": order.customer}


service_token_cache = {"value": "", "expires": 0.0}


def service_token():
    """A short-lived token for calling payments, from Keycloak. Reused until it is about to expire."""
    if time.time() > service_token_cache["expires"] - 30:
        try:
            r = httpx.post(TOKEN_URL, timeout=5, data={
                "grant_type": "client_credentials", "client_id": "orders", "client_secret": ORDERS_CLIENT_SECRET})
            r.raise_for_status()
        except httpx.HTTPError as e:
            logger.error("no token for payments", extra={"fields": {"url": TOKEN_URL, "error": str(e)}})
            raise HTTPException(status_code=502, detail="could not get a token to call payments")
        answer = r.json()
        service_token_cache["value"] = answer["access_token"]
        service_token_cache["expires"] = time.time() + answer["expires_in"]
    return service_token_cache["value"]
def charge(order_id, amount, card_number):
    """Ask the payments service to charge the customer."""
    try:
        r = httpx.post(f"{PAYMENTS_URL}/payments", timeout=5,
                       headers={"Authorization": f"Bearer {service_token()}"},
                       json={"order_id": order_id, "amount": amount, "card_number": card_number})
    except httpx.HTTPError as e:
        logger.error("payments unreachable", extra={"fields": {"url": PAYMENTS_URL, "error": str(e)}})
        raise HTTPException(status_code=502, detail="payments service unreachable")
    if r.status_code != 200:
        logger.error("payments error", extra={"fields": {"status": r.status_code, "answer": r.text}})
        raise HTTPException(status_code=502, detail=f"payments service said {r.status_code}")
    return r.json()
@app.post("/orders", status_code=201)
def place_order(request: OrderRequest, user: User = Depends(current_user)):
    product = PRODUCTS.get(request.product_id)
    if product is None:
        raise HTTPException(status_code=404, detail=f"no product with id {request.product_id}")
    total = order_total(product["price"], request.quantity)

    with Session(engine) as db:
        order = Order(product_id=request.product_id, quantity=request.quantity, total=total, status="new", customer=user.username)
        db.add(order)
        db.commit()
        payment = charge(order.id, total, request.card_number)
        order.status = "paid" if payment["status"] == "approved" else "payment declined"
        level = logging.INFO if order.status == "paid" else logging.WARNING
        logger.log(level, "order placed", extra={"fields": {
            "order_id": order.id, "product_id": request.product_id,
            "quantity": request.quantity, "total": total, "status": order.status, "customer": user.username}})
        db.commit()
        return as_dict(order)


@app.get("/orders/{order_id}")
def get_order(order_id: int, user: User = Depends(current_user)):
    with Session(engine) as db:
        order = db.get(Order, order_id)
        if order is None or order.customer != user.username:
            raise HTTPException(status_code=404, detail=f"no order with id {order_id}")
        return as_dict(order)
@app.get("/orders")
def list_orders(user: User = Depends(current_user)):
    """The signed-in customer's own orders."""
    with Session(engine) as db:
        query = select(Order).where(Order.customer == user.username).order_by(Order.id)
        return [as_dict(order) for order in db.scalars(query)]
