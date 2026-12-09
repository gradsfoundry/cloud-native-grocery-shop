"""Payments service: charges a customer for an order.

There's no real bank here: every card is approved, except the test card
4000 0000 0000 0002, which is always declined.

Only the orders service may take payments. Every request must carry a
short-lived token from Keycloak, issued to the orders client, for payments
(its audience). Payments holds no secret: it checks the token's signature
with Keycloak's public keys.
"""
import os
import uuid

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Payments service")

AUTH_ISSUER = os.environ.get("AUTH_ISSUER", "http://localhost:8080/realms/shop")
AUTH_JWKS_URL = os.environ.get("AUTH_JWKS_URL", AUTH_ISSUER + "/protocol/openid-connect/certs")
ALLOWED_CALLER = "orders"
DECLINED_CARD = "4000000000000002"

keycloak_keys = jwt.PyJWKClient(AUTH_JWKS_URL)


def caller(authorization: str = Header(default="")):
    """Check the caller's token: signed by Keycloak, meant for payments, issued to orders."""
    if not authorization.startswith("Bearer "):
        print("payments: rejected a request without a token")
        raise HTTPException(status_code=401, detail="no token")
    token = authorization.removeprefix("Bearer ")
    try:
        key = keycloak_keys.get_signing_key_from_jwt(token)
        claims = jwt.decode(token, key.key, algorithms=["RS256"], issuer=AUTH_ISSUER, audience="payments")
    except jwt.ExpiredSignatureError:
        print("payments: rejected an expired token")
        raise HTTPException(status_code=401, detail="token expired")
    except jwt.PyJWTError as e:
        print(f"payments: rejected an invalid token: {e}")
        raise HTTPException(status_code=401, detail=f"invalid token: {e}")
    if claims.get("azp") != ALLOWED_CALLER:
        print(f"payments: refused a token issued to {claims.get('azp')}")
        raise HTTPException(status_code=403, detail=f"only {ALLOWED_CALLER} may take payments")
    return claims["azp"]


class PaymentRequest(BaseModel):
    order_id: int
    amount: int = Field(gt=0)  # in cents
    card_number: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "payments"}


@app.post("/payments")
def take_payment(payment: PaymentRequest, client: str = Depends(caller)):
    status = "declined" if payment.card_number == DECLINED_CARD else "approved"
    print(f"payments: order {payment.order_id}, {payment.amount} cents, {status}, for {client}")
    return {"payment_id": str(uuid.uuid4()), "order_id": payment.order_id, "status": status}
