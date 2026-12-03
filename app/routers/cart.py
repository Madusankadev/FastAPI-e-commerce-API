from decimal import Decimal

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select

from ..deps import DB, CurrentUser
from ..models import CartItem, Product
from ..schemas import CartItemIn, CartItemOut, CartItemUpdate, CartOut

router = APIRouter(prefix="/cart", tags=["cart"])


def build_cart(db, user) -> CartOut:
    rows = db.scalars(
        select(CartItem).where(CartItem.user_id == user.id).order_by(CartItem.id)
    ).all()
    items = [
        CartItemOut(product=r.product, quantity=r.quantity, subtotal=r.product.price * r.quantity)
        for r in rows
    ]
    return CartOut(items=items, total=sum((i.subtotal for i in items), Decimal("0")))


def active_product(db, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if not product or not product.is_active:
        raise HTTPException(404, "Product not found")
    return product


def find_item(db, user, product_id: int) -> CartItem | None:
    return db.scalar(
        select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id)
    )


@router.get("", response_model=CartOut)
def get_cart(db: DB, user: CurrentUser):
    return build_cart(db, user)


@router.post("/items", response_model=CartOut, status_code=201)
def add_item(data: CartItemIn, db: DB, user: CurrentUser):
    product = active_product(db, data.product_id)
    item = find_item(db, user, product.id)
    new_qty = data.quantity + (item.quantity if item else 0)
    if new_qty > product.stock:
        raise HTTPException(400, f"Only {product.stock} in stock")
    if item:
        item.quantity = new_qty
    else:
        db.add(CartItem(user_id=user.id, product_id=product.id, quantity=new_qty))
    db.commit()
    return build_cart(db, user)


@router.patch("/items/{product_id}", response_model=CartOut)
def set_quantity(product_id: int, data: CartItemUpdate, db: DB, user: CurrentUser):
    item = find_item(db, user, product_id)
    if not item:
        raise HTTPException(404, "Item not in cart")
    if data.quantity > item.product.stock:
        raise HTTPException(400, f"Only {item.product.stock} in stock")
    item.quantity = data.quantity
    db.commit()
    return build_cart(db, user)


@router.delete("/items/{product_id}", response_model=CartOut)
def remove_item(product_id: int, db: DB, user: CurrentUser):
    item = find_item(db, user, product_id)
    if not item:
        raise HTTPException(404, "Item not in cart")
    db.delete(item)
    db.commit()
    return build_cart(db, user)


@router.delete("", response_model=CartOut)
def clear_cart(db: DB, user: CurrentUser):
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    db.commit()
    return build_cart(db, user)
