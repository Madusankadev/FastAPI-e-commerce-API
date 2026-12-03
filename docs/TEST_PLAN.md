# Test Plan — E-commerce REST API

| | |
|---|---|
| **Product** | E-commerce backend (FastAPI + SQLAlchemy) |
| **Document version** | 1.0 |
| **Test levels covered** | API (integration) testing, regression testing, exploratory testing |

## 1. Introduction
This plan describes how the quality of the E-commerce API is assessed: what is tested, how, with which tools, and when testing is considered complete. It is based on the requirements in section 4 and the behaviour documented in the OpenAPI specification (`docs/openapi.json`).

## 2. Scope

**In scope**
- Authentication and authorization (registration, login, JWT handling, admin vs customer roles)
- Catalog management and browsing (search, filter, sort, pagination, soft delete)
- Shopping cart (add / update / remove, stock limits, per-user isolation)
- Checkout and order lifecycle (stock reservation, cancellation, status transitions)
- Input validation, error handling and HTTP status codes

**Out of scope**
- Payment processing (not implemented; orders stay `pending` until an admin marks them paid)
- Performance / load testing, penetration testing
- Frontend / UI testing (there is no UI)

## 3. Test items
All endpoints in `docs/openapi.json` (14 paths). Interactive docs are available at `/docs` when the server is running.

## 4. Requirements under test
| ID | Requirement |
|---|---|
| REQ-AUTH-01 | A visitor can register with a valid, unique email and a password of 8–72 characters. |
| REQ-AUTH-02 | A registered user can log in and receives a time-limited bearer token. |
| REQ-AUTH-03 | Protected endpoints reject missing, malformed, expired and forged tokens with 401. |
| REQ-AUTH-04 | Admin-only endpoints reject normal users with 403. |
| REQ-CAT-01 | Anyone can browse active products with search, category/price filters, sorting and pagination. |
| REQ-CAT-02 | Only admins can create, update and delete products and categories. |
| REQ-CAT-03 | Product data is validated (positive price with ≤2 decimals, non-negative stock, non-blank name). |
| REQ-CAT-04 | Deleting a product hides it but keeps historical orders valid (soft delete). |
| REQ-CART-01 | A user can manage only their own cart; quantities are limited to available stock. |
| REQ-CART-02 | Cart totals are calculated correctly and exclude unavailable products. |
| REQ-ORD-01 | Checkout converts the cart into an order, reduces stock and empties the cart — atomically. |
| REQ-ORD-02 | An order stores a snapshot of product name and price at purchase time. |
| REQ-ORD-03 | Users see only their own orders (admins can see all). |
| REQ-ORD-04 | Pending orders can be cancelled, which restores stock exactly once. |
| REQ-ORD-05 | Order status follows a defined lifecycle (see state diagram below). |

### Order status lifecycle
```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> paid
    pending --> cancelled
    paid --> shipped
    paid --> cancelled
    shipped --> delivered
    delivered --> [*]
    cancelled --> [*]
```

## 5. Test approach

| Type | What it checks | How |
|---|---|---|
| Functional (positive) | Each requirement works with valid input | pytest, Postman |
| Negative | Invalid input, missing auth, wrong role, unknown ids give correct 4xx — never 5xx | pytest, Postman |
| Boundary value analysis | Quantity 0/1/100/101, password length 7/8/72/73, price 0 / 0.01 / 3 decimals, `limit` 0/1/100/101 | parametrized pytest |
| Equivalence partitioning | Valid / invalid classes for emails, prices, statuses, query parameters | parametrized pytest |
| State-transition testing | Every allowed and forbidden order status transition | `test_orders.py` |
| Authorization testing | Anonymous vs customer vs admin on every protected endpoint; cross-user access | pytest, Postman |
| Data-integrity testing | Atomic checkout rollback, stock restored once, price snapshot | pytest |
| Regression testing | One automated test per fixed defect, tagged `@pytest.mark.regression` | pytest |
| Exploratory testing | Error guessing and unusual input to discover unscripted defects | manual, see `docs/BUG_REPORTS.md` |

**Test design principles:** each automated test is independent (fresh database per test), asserts one behaviour, and has a name that states the expected behaviour.

## 6. Test environment and tools
| Item | Choice |
|---|---|
| Runtime | Python 3.10 – 3.12 |
| Database | SQLite (temporary file per test run) |
| Automation | pytest, FastAPI `TestClient`, pytest-cov |
| API testing | Postman collection run by Postman or `newman` |
| CI | GitHub Actions (pytest matrix + newman job) |
| Defect tracking | GitHub Issues using the bug template; reports in `docs/BUG_REPORTS.md` |

## 7. Entry and exit criteria
**Entry:** the application starts, `/health` returns `ok`, and the database can be created.

**Exit:**
- 100% of automated tests pass on all supported Python versions
- No open Critical or High defects
- Every requirement in section 4 is covered by at least one test case (`docs/TEST_CASES.md`)
- Statement coverage of `app/` is at least 90%

## 8. Defect management
| Severity | Meaning |
|---|---|
| Critical | Data loss/corruption, security breach, or system unusable |
| High | Server error (5xx) or broken core business rule with no workaround |
| Medium | Incorrect behaviour with a workaround, or misleading output |
| Low | Cosmetic or very unlikely edge case |

Lifecycle: **New → Confirmed → Fixed → Verified (regression test added) → Closed.**
A defect is closed only after a regression test that fails without the fix and passes with it.

## 9. Risks
| Risk | Mitigation |
|---|---|
| Concurrent checkouts could oversell stock | Stock is decremented with a conditional `UPDATE`; atomic rollback is tested. A true concurrency test against PostgreSQL is future work. |
| SQLite differs from production databases | Keep SQL portable; run the suite against PostgreSQL in CI as a next step. |
| Payments are not implemented | Explicitly out of scope; the status flow is tested up to `paid`. |

## 10. Deliverables
Test plan (this file) · Test cases (`docs/TEST_CASES.md`) · Bug reports (`docs/BUG_REPORTS.md`) · Automated suite (`tests/`) · Postman collection (`postman/`) · CI pipeline (`.github/workflows/ci.yml`)

## 11. Results summary
| Metric | Result |
|---|---|
| Automated tests | 86 passing |
| Statement coverage of `app/` | 98% |
| Postman collection | 33 requests, 47 assertions, 0 failures |
| Defects found by exploratory testing | 5 (all fixed and covered by regression tests) |
