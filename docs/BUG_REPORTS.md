# Bug Reports

Defects found through **exploratory testing** (error guessing and boundary probing) of the API. Each was fixed and is guarded by a regression test that **fails on the unfixed code and passes on the fixed code**.

| ID | Title | Severity | Priority | Status |
|---|---|---|---|---|
| [BUG-001](#bug-001) | PATCH with `null` on a required field returns 500 | High | P1 | Fixed & verified |
| [BUG-002](#bug-002) | Whitespace-only product/category names accepted | Medium | P3 | Fixed & verified |
| [BUG-003](#bug-003) | Deactivated product still counted in cart total | Medium | P2 | Fixed & verified |
| [BUG-004](#bug-004) | Order status can move backwards or skip steps | High | P1 | Fixed & verified |
| [BUG-005](#bug-005) | Search treats `%` and `_` as SQL wildcards | Low | P4 | Fixed & verified |

---

## BUG-001
**PATCH with `null` on a required field returns 500** — *High / P1*

**Environment:** v1.0, SQLite, Python 3.12 · **Found by:** error guessing

**Steps to reproduce**
1. Log in as admin and create a product (`POST /products`).
2. Send `PATCH /products/{id}` with body `{"price": null}` (also reproducible with `name`, `stock`, `is_active`).

**Expected:** `422 Unprocessable Entity` with a validation message.
**Actual:** `500 Internal Server Error`. Server log: `IntegrityError: NOT NULL constraint failed: products.price`.

**Root cause:** the update used `model_dump(exclude_unset=True)`, which keeps fields explicitly set to `null`; the value was written to a `NOT NULL` column.
**Fix:** `ProductUpdate` now has a validator that rejects explicit `null` for required fields. `category_id` stays nullable so a category can still be cleared.
**Regression tests:** `tests/test_regressions.py::test_bug_001_*`
**Why it matters:** an unhandled 500 caused by client input exposes internals and indicates missing input validation.

---

## BUG-002
**Whitespace-only product/category names accepted** — *Medium / P3*

**Steps:** `POST /products` with `{"name": "   ", "price": "1.00", "stock": 1}`.
**Expected:** `422`. **Actual:** `201` — a product with an invisible name appears in the catalog.
**Root cause:** `min_length=1` counts spaces as characters.
**Fix:** names are stripped (`StringConstraints(strip_whitespace=True, min_length=1)`) so blank names are rejected and surrounding spaces are trimmed.
**Regression tests:** `test_bug_002_*` (blank product, blank category, trimming).

---

## BUG-003
**Deactivated product still counted in cart total** — *Medium / P2*

**Steps**
1. Customer adds product A (10.00) and product B (100.00) to the cart.
2. Admin deletes (deactivates) product B.
3. Customer calls `GET /cart`, then `POST /orders`.

**Expected:** the cart indicates B is unavailable and does not charge for it.
**Actual:** the cart total still includes B (110.00); checkout then fails with `400`, which is confusing because the displayed total can never be paid.
**Fix:** each cart item now has an `available` flag; unavailable items are shown but excluded from the total. Checkout still refuses to proceed until they are removed.
**Regression test:** `test_bug_003_deactivated_product_flagged_and_excluded_from_cart_total`

---

## BUG-004
**Order status can move backwards or skip steps** — *High / P1*

**Steps**
1. Place an order; as admin set the status to `delivered`.
2. Set the status back to `pending`.
3. As the customer, `POST /orders/{id}/cancel`.

**Expected:** invalid transitions are rejected.
**Actual:** all three calls succeed, so a delivered order can be cancelled and its quantity **added back to stock** although the goods were already shipped — an inventory integrity problem. `pending → delivered` was also accepted.
**Root cause:** the status endpoint accepted any value from the allowed list without checking the current state.
**Fix:** an explicit transition table (`pending → paid|cancelled`, `paid → shipped|cancelled`, `shipped → delivered`; `delivered` and `cancelled` are final). Invalid changes return `400`. Stock is restored only on a valid cancellation.
**Regression tests:** `test_orders.py::test_invalid_status_transitions_rejected` (4 scenarios).

---

## BUG-005
**Search treats `%` and `_` as SQL wildcards** — *Low / P4*

**Steps:** `GET /products?q=%25` (the search term `%`).
**Expected:** only products whose name contains a literal `%`. **Actual:** every product is returned (`_` matches any single character likewise).
**Fix:** user input is escaped before being used in the `ILIKE` pattern.
**Regression tests:** `test_bug_005_like_wildcards_are_treated_literally`

---

## Test-infrastructure issue (not a product defect)
While setting up the suite on Windows, the first version of the fixtures reused a `test_shop.db` file that SQLite kept locked and that survived between runs, so later runs failed with `401` on login and `PermissionError` on cleanup. **Fix:** each run uses a fresh temporary database, `engine.dispose()` releases the file before deletion, and every test starts from empty tables. Lesson: tests must not depend on data left by earlier runs.
