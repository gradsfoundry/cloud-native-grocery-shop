import json
import os

from fastapi import FastAPI, HTTPException

PRODUCTS_FILE = os.environ.get("PRODUCTS_FILE", "../../data/products.json")

app = FastAPI(title="Orders service")


def load_products():
    with open(PRODUCTS_FILE, encoding="utf-8") as f:
        return {product["id"]: product for product in json.load(f)}


PRODUCTS = load_products()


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
