# Test Cases

Manual test cases with their automated counterparts. Every case is also executed by the Postman collection or the pytest suite (see the last column).

**Legend** — *Type*: Positive / Negative / Boundary · *Priority*: High = core business rule or security, Medium = important behaviour, Low = edge case

| ID | Requirement | Title | Steps | Expected result | Type | Priority | Automated test |
|---|---|---|---|---|---|---|---|
| TC-AUTH-01 | REQ-AUTH-01 | Register with valid data | POST /auth/register with valid email + 8-char password | 201; body has id/email, no password fields | Positive | High | test_auth.py::test_register_success_hides_password |
| TC-AUTH-02 | REQ-AUTH-01 | Duplicate email rejected | Register the same email twice | Second call returns 409 | Negative | High | test_auth.py::test_register_duplicate_email_is_rejected_case_insensitively |
| TC-AUTH-03 | REQ-AUTH-01 | Duplicate email is case-insensitive | Register `a@x.com`, then `A@X.COM` | 409 | Negative | Medium | same as above (parametrized) |
| TC-AUTH-04 | REQ-AUTH-01 | Invalid email / password length | Send bad email, 7-char password, 73-char password, missing fields | 422 for each | Boundary | High | test_auth.py::test_register_validation_errors |
| TC-AUTH-05 | REQ-AUTH-02 | Login with valid credentials | POST /auth/login (form data) | 200 and bearer token | Positive | High | test_auth.py::test_login_success_returns_bearer_token |
| TC-AUTH-06 | REQ-AUTH-02 | Login with wrong password / unknown user | POST /auth/login with bad credentials | 401 | Negative | High | test_auth.py::test_login_failure |
| TC-AUTH-07 | REQ-AUTH-03 | Protected endpoint without token | GET /auth/me with no header | 401 | Negative | High | test_auth.py::test_me_requires_token |
| TC-AUTH-08 | REQ-AUTH-03 | Malformed token | Send `Bearer junk` | 401 | Negative | High | test_auth.py::test_me_rejects_garbage_token |
| TC-AUTH-09 | REQ-AUTH-03 | Expired token | Send a token whose `exp` is in the past | 401 | Negative | High | test_auth.py::test_me_rejects_expired_token |
| TC-AUTH-10 | REQ-AUTH-03 | Token signed with another key | Send a forged token | 401 | Negative (security) | High | test_auth.py::test_me_rejects_token_signed_with_wrong_key |
| TC-AUTH-11 | REQ-AUTH-04 | Only configured email becomes admin | Register admin email and another email, call /auth/me | `is_admin` true only for admin email | Positive | High | test_auth.py::test_admin_flag_only_for_configured_email |
| TC-CAT-01 | REQ-CAT-02 | Anonymous cannot create product | POST /products without token | 401 | Negative | High | test_catalog.py::test_create_product_requires_authentication |
| TC-CAT-02 | REQ-AUTH-04 | Customer cannot create product/category | POST /products as customer | 403 | Negative | High | test_catalog.py::test_create_product_forbidden_for_normal_user |
| TC-CAT-03 | REQ-CAT-03 | Invalid product data | Price 0, -5, 10.999; stock -1; blank name; missing name | 422 for each | Boundary | High | test_catalog.py::test_create_product_validation |
| TC-CAT-04 | REQ-CAT-03 | Whitespace-only name | POST product with name `"   "` | 422 (was accepted — BUG-002) | Negative | Medium | test_regressions.py::test_bug_002_* |
| TC-CAT-05 | REQ-CAT-01 | Search by name, case-insensitive | GET /products?q=fastapi | Only matching products | Positive | High | test_catalog.py::test_search_is_case_insensitive |
| TC-CAT-06 | REQ-CAT-01 | Search treats `%` and `_` literally | GET /products?q=%25 | Only names containing `%` (was matching all — BUG-005) | Negative | Low | test_regressions.py::test_bug_005_* |
| TC-CAT-07 | REQ-CAT-01 | Filter by category and price range | GET with category_id, min_price, max_price | Only matching products | Positive | Medium | test_catalog.py::test_filter_* |
| TC-CAT-08 | REQ-CAT-01 | Sort by price | GET ?sort=price_asc / price_desc | Correct order | Positive | Medium | test_catalog.py::test_sorting_by_price |
| TC-CAT-09 | REQ-CAT-01 | Pagination | GET ?limit=2&offset=2 with 5 products | 2 items, total 5, offset 2 | Positive | Medium | test_catalog.py::test_pagination |
| TC-CAT-10 | REQ-CAT-01 | Invalid query parameters | limit 0 / 101, offset -1, unknown sort | 422 | Boundary | Medium | test_catalog.py::test_invalid_query_params |
| TC-CAT-11 | REQ-CAT-02 | Partial update | PATCH only `price` | Only price changes | Positive | Medium | test_catalog.py::test_partial_update_changes_only_given_fields |
| TC-CAT-12 | REQ-CAT-03 | PATCH with null for required field | PATCH `{"price": null}` | 422 (was 500 — BUG-001) | Negative | High | test_regressions.py::test_bug_001_* |
| TC-CAT-13 | REQ-CAT-04 | Soft delete hides product | DELETE product, then GET it and list | 404 and absent from list | Positive | High | test_catalog.py::test_soft_deleted_product_is_hidden |
| TC-CART-01 | REQ-CART-01 | Cart requires login | GET /cart without token | 401 | Negative | High | test_cart.py::test_cart_requires_authentication |
| TC-CART-02 | REQ-CART-02 | Add item and compute total | Add 2 x 19.99 | total = 39.98 | Positive | High | test_cart.py::test_add_item_and_total |
| TC-CART-03 | REQ-CART-01 | Same product accumulates | Add qty 2 then qty 3 | One line, qty 5 | Positive | Medium | test_cart.py::test_adding_same_product_accumulates_quantity |
| TC-CART-04 | REQ-CART-01 | Cannot exceed stock | Add more than stock, and exceed via accumulation | 400 | Boundary | High | test_cart.py::test_cannot_exceed_stock* |
| TC-CART-05 | REQ-CART-01 | Quantity boundaries | qty 0, -1, 101 | 422 | Boundary | Medium | test_cart.py::test_quantity_boundaries |
| TC-CART-06 | REQ-CART-01 | Unknown product | Add product id 9999 | 404 | Negative | Medium | test_cart.py::test_add_unknown_product_404 |
| TC-CART-07 | REQ-CART-01 | Update, remove and clear | PATCH qty, DELETE item, DELETE cart | Cart reflects each change; removing a missing item gives 404 | Positive | Medium | test_cart.py::test_set_quantity / test_remove_* / test_clear_cart |
| TC-CART-08 | REQ-CART-01 | Carts are isolated | User A adds item; user B views cart | B sees an empty cart | Negative (security) | High | test_cart.py::test_carts_are_isolated_between_users |
| TC-CART-09 | REQ-CART-02 | Deactivated product in cart | Add product, admin deletes it, view cart | Item flagged `available:false`, excluded from total, checkout 400 (BUG-003) | Negative | Medium | test_regressions.py::test_bug_003_* |
| TC-ORD-01 | REQ-ORD-01 | Checkout with empty cart | POST /orders with empty cart | 400 | Negative | High | test_orders.py::test_checkout_with_empty_cart_rejected |
| TC-ORD-02 | REQ-ORD-01 | Successful checkout | Add 2 items, POST /orders | 201, status pending, stock reduced by 2, cart empty | Positive | High | test_orders.py::test_checkout_creates_order_* |
| TC-ORD-03 | REQ-ORD-02 | Price/name snapshot | Order, then admin changes price and name | Order keeps original values | Positive | High | test_orders.py::test_order_keeps_price_snapshot_after_price_change |
| TC-ORD-04 | REQ-ORD-01 | Atomic checkout | Cart with A (ok) and B (stock dropped); checkout | 409; A's stock unchanged; cart intact; no order created | Negative (data integrity) | High | test_orders.py::test_checkout_is_atomic_* |
| TC-ORD-05 | REQ-ORD-03 | Order visibility | User B requests user A's order | 404; admin gets 200 | Negative (security) | High | test_orders.py::test_user_sees_only_own_orders |
| TC-ORD-06 | REQ-ORD-04 | Cancel pending order | POST /orders/{id}/cancel | status cancelled, stock restored | Positive | High | test_orders.py::test_cancel_pending_order_restocks |
| TC-ORD-07 | REQ-ORD-04 | Cancel twice | Cancel the same order again | 400; stock not restored twice | Negative | High | test_orders.py::test_cancel_twice_* |
| TC-ORD-08 | REQ-ORD-04 | Cancel another user's order | User B cancels user A's order | 404 | Negative (security) | High | test_orders.py::test_other_user_cannot_cancel_order |
| TC-ORD-09 | REQ-ORD-05 | Valid lifecycle | Admin: pending → paid → shipped → delivered | Each returns 200 | Positive | High | test_orders.py::test_valid_status_lifecycle |
| TC-ORD-10 | REQ-ORD-05 | Invalid transitions | delivered → pending, pending → delivered, cancelled → paid, delivered → cancelled | 400 for each (BUG-004) | Negative (state) | High | test_orders.py::test_invalid_status_transitions_rejected |
| TC-ORD-11 | REQ-AUTH-04 | Status change needs admin | Customer PATCH status | 403 | Negative | High | test_orders.py::test_status_change_requires_admin |

**Total: 44 test cases** (the pytest suite expands them into 86 executable tests through parametrization).

## Requirement coverage

| Requirement | Test cases |
|---|---|
| REQ-AUTH-01 | TC-AUTH-01, TC-AUTH-02, TC-AUTH-03, TC-AUTH-04 |
| REQ-AUTH-02 | TC-AUTH-05, TC-AUTH-06 |
| REQ-AUTH-03 | TC-AUTH-07, TC-AUTH-08, TC-AUTH-09, TC-AUTH-10 |
| REQ-AUTH-04 | TC-AUTH-11, TC-CAT-02, TC-ORD-11 |
| REQ-CART-01 | TC-CART-01, TC-CART-03, TC-CART-04, TC-CART-05, TC-CART-06, TC-CART-07, TC-CART-08 |
| REQ-CART-02 | TC-CART-02, TC-CART-09 |
| REQ-CAT-01 | TC-CAT-05, TC-CAT-06, TC-CAT-07, TC-CAT-08, TC-CAT-09, TC-CAT-10 |
| REQ-CAT-02 | TC-CAT-01, TC-CAT-11 |
| REQ-CAT-03 | TC-CAT-03, TC-CAT-04, TC-CAT-12 |
| REQ-CAT-04 | TC-CAT-13 |
| REQ-ORD-01 | TC-ORD-01, TC-ORD-02, TC-ORD-04 |
| REQ-ORD-02 | TC-ORD-03 |
| REQ-ORD-03 | TC-ORD-05 |
| REQ-ORD-04 | TC-ORD-06, TC-ORD-07, TC-ORD-08 |
| REQ-ORD-05 | TC-ORD-09, TC-ORD-10 |
