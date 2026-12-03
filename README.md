# E-commerce REST API

[![CI](https://github.com/YOUR_USERNAME/fastapi-ecommerce/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/fastapi-ecommerce/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20|%203.11%20|%203.12-blue)
![Tests](https://img.shields.io/badge/tests-86%20passing-brightgreen)
![Coverage](https://img.shields.io/badge/coverage-98%25-brightgreen)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

A backend for an online shop built with **FastAPI**, **SQLAlchemy 2.0** and **JWT authentication** — plus a complete **quality engineering package**: test plan, test cases, bug reports, automated tests, a Postman collection and CI.

## Features
- **Auth:** registration, login, JWT bearer tokens, bcrypt password hashing, admin and customer roles
- **Catalog:** categories and products with search, category/price filters, sorting and pagination; soft delete
- **Cart:** per-user cart with stock-aware quantity limits and totals
- **Orders:** atomic checkout (no overselling), price snapshots, cancellation with restock, validated status lifecycle
- **Validation and errors:** consistent 4xx responses, never a 5xx for bad input

## Quality engineering highlights
| | |
|---|---|
| Automated tests | **86** pytest tests, **98%** statement coverage, independent tests on a fresh database |
| Techniques | Boundary value analysis, equivalence partitioning, state-transition testing, authorization and data-integrity testing |
| API testing | Postman collection: **33 requests / 47 assertions**, runnable with `newman` |
| Defects | **5** found by exploratory testing, each fixed with a regression test that fails without the fix |
| CI | GitHub Actions: pytest on Python 3.10 / 3.11 / 3.12, plus the Postman collection |

Documents: [Test Plan](docs/TEST_PLAN.md) · [Test Cases](docs/TEST_CASES.md) · [Bug Reports](docs/BUG_REPORTS.md) · [OpenAPI spec](docs/openapi.json)

## Architecture
```mermaid
flowchart LR
    Client[Client / Postman] -->|HTTP + JWT| API[FastAPI routers]
    API --> Deps[Dependencies: auth, roles, DB session]
    API --> Schemas[Pydantic validation]
    API --> ORM[SQLAlchemy models]
    ORM --> DB[(SQLite / PostgreSQL)]
```

### Data model
```mermaid
erDiagram
    USER ||--o{ CART_ITEM : has
    USER ||--o{ ORDER : places
    CATEGORY ||--o{ PRODUCT : groups
    PRODUCT ||--o{ CART_ITEM : "in"
    ORDER ||--|{ ORDER_ITEM : contains
    PRODUCT ||--o{ ORDER_ITEM : "snapshot of"
```

## Project structure
```
app/
  main.py          # app factory, CORS, router registration
  config.py        # settings from environment variables
  database.py      # engine and session
  models.py        # SQLAlchemy models
  schemas.py       # Pydantic request/response models
  security.py      # password hashing and JWT
  deps.py          # current-user and admin dependencies
  routers/         # auth, products, cart, orders
tests/             # pytest suite (unit-style API tests, regression, e2e)
postman/           # Postman collection with assertions
docs/              # test plan, test cases, bug reports, OpenAPI spec
.github/workflows/ # CI pipeline
```

## Getting started
```bash
git clone https://github.com/Madusankadev/FastAPI-e-commerce-API.git
cd fastapi-ecommerce

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

uvicorn app.main:app --reload
```
Open **http://127.0.0.1:8000/docs** for interactive Swagger UI.

### Configuration
Set environment variables (see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./shop.db` | Any SQLAlchemy URL, e.g. PostgreSQL |
| `SECRET_KEY` | dev value | **Set a long random value in production** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime |
| `ADMIN_EMAIL` | `admin@example.com` | The account registered with this email becomes admin |

## API overview
| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register` · `POST /auth/login` · `GET /auth/me` |
| Catalog | `GET /products` · `GET /products/{id}` · `GET /categories` |
| Admin catalog | `POST /categories` · `POST /products` · `PATCH /products/{id}` · `DELETE /products/{id}` |
| Cart | `GET /cart` · `POST /cart/items` · `PATCH`/`DELETE /cart/items/{product_id}` · `DELETE /cart` |
| Orders | `POST /orders` · `GET /orders` · `GET /orders/{id}` · `POST /orders/{id}/cancel` |
| Admin orders | `PATCH /orders/{id}/status` |

Order status flow: `pending → paid → shipped → delivered`, with `cancelled` allowed from `pending` and `paid`.

## Running the tests
```bash
pip install -r requirements-dev.txt

pytest                              # all tests
pytest -m regression                # only regression tests for fixed bugs
pytest -m e2e                       # end-to-end journey
pytest --cov=app --cov-report=term-missing
```

### Postman / newman
1. Start the API (`uvicorn app.main:app`).
2. Import `postman/ecommerce.postman_collection.json` into Postman and run the collection, **or**:
   ```bash
   npx newman run postman/ecommerce.postman_collection.json
   ```
The requests chain automatically (tokens, product id and order id are stored in collection variables) and the collection creates a unique customer on every run.

## Known limitations / roadmap
- No real payment integration (orders stay `pending` until an admin marks them paid) — Stripe + webhook planned
- Schema is created on startup; Alembic migrations planned
- Add rate limiting on login, refresh tokens, and a PostgreSQL job in CI
- Concurrency test for simultaneous checkouts on PostgreSQL

## License
MIT — see [LICENSE](LICENSE).
