"""Payments tests. They sign their own tokens with a test key, standing in for Keycloak."""
import time

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

import main

test_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class TestKeys:
    """Stands in for Keycloak's public keys."""

    def get_signing_key_from_jwt(self, token):
        return jwt.PyJWK.from_dict(jwt.algorithms.RSAAlgorithm.to_jwk(test_key.public_key(), as_dict=True))


main.keycloak_keys = TestKeys()
client = TestClient(main.app)
CARD = "4111111111111111"


def token(azp="orders", aud="payments", lifetime=300):
    now = int(time.time())
    claims = {"iss": main.AUTH_ISSUER, "aud": aud, "azp": azp, "iat": now, "exp": now + lifetime}
    return {"Authorization": "Bearer " + jwt.encode(claims, test_key, algorithm="RS256")}


def pay(headers, card=CARD):
    return client.post("/payments", headers=headers, json={"order_id": 1, "amount": 250, "card_number": card})


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_approves_a_normal_card():
    r = pay(token())
    assert r.status_code == 200
    assert r.json()["status"] == "approved"


def test_declines_the_test_card():
    assert pay(token(), card="4000000000000002").json()["status"] == "declined"


def test_rejects_a_request_without_a_token():
    assert pay({}).status_code == 401


def test_rejects_the_old_api_key():
    assert pay({"X-API-Key": "dev-payments-key"}).status_code == 401


def test_rejects_an_expired_token():
    r = pay(token(lifetime=-60))
    assert r.status_code == 401
    assert r.json()["detail"] == "token expired"


def test_rejects_a_token_meant_for_another_service():
    assert pay(token(aud="something-else")).status_code == 401


def test_refuses_a_token_issued_to_another_client():
    assert pay(token(azp="shop-app")).status_code == 403
