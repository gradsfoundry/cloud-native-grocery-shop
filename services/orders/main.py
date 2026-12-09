from fastapi import FastAPI

app = FastAPI(title="Orders service")


@app.get("/health")
def health():
    return {"status": "ok", "service": "orders"}


@app.get("/version")
def version():
    return {"version": "0.1.0"}
