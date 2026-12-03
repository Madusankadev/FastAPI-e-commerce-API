from decimal import Decimal

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select, update

from ..deps import DB, AdminUser, CurrentUser
from ..models import CartItem, Order, OrderItem, Product
from ..schemas import OrderOut, OrderStatusUpdate

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderOut, status_code=201)
def checkout(db: DB, user: CurrentUser):
    """Turn the cart into an order, reserving stock atomically."""
    cart = db.scalars(select(CartItem).where(CartItem.user_id == user.id)).all()
    if not cart:
        raise HTTPException(400, "Cart is empty")

    order = Order(user_id=user.id, total=Decimal("0"))
    total = Decimal("0")
    for ci in cart:
        p = ci.product
        if not p.is_active:
            raise HTTPException(400, f"'{p.name}' is no longer available")
        # Conditional UPDATE prevents overselling under concurrent checkouts
        res = db.execute(
            update(Product)
            .where(Product.id == p.id, Product.stock >= ci.quantity)
            .values(stock=Product.stock - ci.quantity)
        )
        if res.rowcount == 0:
            db.rollback()
            raise HTTPException(409, f"Insufficient stock for '{p.name}'")
        order.items.append(
            OrderItem(product_id=p.id, product_name=p.name, unit_price=p.price, quantity=ci.quantity)
        )
        total += p.price * ci.quantity

    order.total = total
    db.add(order)
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    db.commit()
    return order


@router.get("", response_model=list[OrderOut])
def my_orders(db: DB, user: CurrentUser):
    return db.scalars(
        select(Order).where(Order.user_id == user.id).order_by(Order.id.desc())
    ).all()


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: DB, user: CurrentUser):
    order = db.get(Order, order_id)
    if not order or (order.user_id != user.id and not user.is_admin):
        raise HTTPException(404, "Order not found")
    return order


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, db: DB, user: CurrentUser):
    order = db.get(Order, order_id)
    if not order or order.user_id != user.id:
        raise HTTPException(404, "Order not found")
    if order.status != "pending":
        raise HTTPException(400, "Only pending orders can be cancelled")
    restock(db, order)
    order.status = "cancelled"
    db.commit()
    return order


@router.patch("/{order_id}/status", response_model=OrderOut)
def set_status(order_id: int, data: OrderStatusUpdate, db: DB, _: AdminUser):
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(404, "Order not found")
    if order.status == "cancelled":
        raise HTTPException(400, "Order is already cancelled")
    if data.status == "cancelled":
        restock(db, order)
    order.status = data.status
    db.commit()
    return order


def restock(db, order: Order):
    for item in order.items:
        db.execute(
            update(Product).where(Product.id == item.product_id)
            .values(stock=Product.stock + item.quantity)
        )
