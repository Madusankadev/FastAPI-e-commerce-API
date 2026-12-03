import os
import pathlib
import shutil
import tempfile

_tmpdir = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = "sqlite:///" + pathlib.Path(_tmpdir, "test_shop.db").as_posix()
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["SECRET_KEY"] = "f2ddb2439a9830f3dd34c874ba6491828fa344e7f91bfeb7781d68a9d07cb980"

import pytest
from fastapi.testclient import TestClient

from app.database import engine
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
    engine.dispose()  # release the SQLite file (required on Windows)
    shutil.rmtree(_tmpdir, ignore_errors=True)


def login(client, email, password="password123"):
    reg = client.post("/auth/register", json={"email": email, "password": password})
    assert reg.status_code in (201, 409), reg.text
    r = client.post("/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_full_shopping_flow(client):
    admin = login(client, "admin@example.com")
    user = login(client, "bob@example.com")

    assert client.get("/auth/me", headers=admin).json()["is_admin"] is True
    assert client.get("/auth/me", headers=user).json()["is_admin"] is False

    # only admins manage the catalog
    assert client.post("/categories", json={"name": "Books"}, headers=user).status_code == 403
    cat = client.post("/categories", json={"name": "Books"}, headers=admin).json()
    p = client.post(
        "/products",
        json={"name": "FastAPI Handbook", "price": "19.99", "stock": 5, "category_id": cat["id"]},
        headers=admin,
    ).json()

    # browse + search
    r = client.get("/products", params={"q": "fastapi", "category_id": cat["id"]}).json()
    assert r["total"] == 1

    # cart
    assert client.post("/cart/items", json={"product_id": p["id"], "quantity": 9}, headers=user).status_code == 400
    cart = client.post("/cart/items", json={"product_id": p["id"], "quantity": 2}, headers=user).json()
    assert float(cart["total"]) == 39.98

    # checkout reduces stock and empties cart
    order = client.post("/orders", headers=user)
    assert order.status_code == 201
    assert client.get("/cart", headers=user).json()["items"] == []
    assert client.get(f"/products/{p['id']}").json()["stock"] == 3

    # users can't see others' orders; cancelling restocks
    other = login(client, "eve@example.com")
    oid = order.json()["id"]
    assert client.get(f"/orders/{oid}", headers=other).status_code == 404
    assert client.post(f"/orders/{oid}/cancel", headers=user).json()["status"] == "cancelled"
    assert client.get(f"/products/{p['id']}").json()["stock"] == 5


def test_auth_required(client):
    assert client.get("/cart").status_code == 401
    assert client.post("/auth/login", data={"username": "x@y.com", "password": "nope12345"}).status_code == 401