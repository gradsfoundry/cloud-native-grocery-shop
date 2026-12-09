# Grocery shop
![CI](https://github.com/gradsfoundry/cloud-native-grocery-shop/actions/workflows/ci.yml/badge.svg)

The backend of an online grocery shop. Customers browse products, place orders and pay for them.

## What it does

- Products: the shop's catalogue, in `data/products.json`
- Orders and payments: coming soon

## Run it

You need Docker Desktop. Then:

```
docker compose up -d --build
```

Orders answers on http://localhost:8000, for example http://localhost:8000/products.
## Built by

Demo Grad, with [Grads Foundry](https://gradsfoundry.io)

## Built with

- Git and GitHub
- Python and FastAPI
- Docker and PostgreSQL
- GitHub Actions
