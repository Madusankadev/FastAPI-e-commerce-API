from decimal import Decimal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select

from ..deps import DB, AdminUser
from ..models import Category, Product
from ..schemas import (CategoryCreate, CategoryOut, Page, ProductCreate,
                       ProductOut, ProductUpdate)

router = APIRouter(tags=["catalog"])


# ---- categories
@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: DB):
    return db.scalars(select(Category).order_by(Category.name)).all()


@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(data: CategoryCreate, db: DB, _: AdminUser):
    if db.scalar(select(Category).where(Category.name == data.name)):
        raise HTTPException(409, "Category already exists")
    cat = Category(name=data.name)
    db.add(cat)
    db.commit()
    return cat


# ---- products
@router.get("/products", response_model=Page)
def list_products(
    db: DB,
    q: str | None = Query(None, description="Search in name"),
    category_id: int | None = None,
    min_price: Decimal | None = Query(None, ge=0),
    max_price: Decimal | None = Query(None, ge=0),
    sort: str = Query("newest", pattern="^(newest|price_asc|price_desc)$"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    stmt = select(Product).where(Product.is_active.is_(True))
    if q:
        stmt = stmt.where(Product.name.ilike(f"%{q}%"))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    if min_price is not None:
        stmt = stmt.where(Product.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Product.price <= max_price)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    order = {
        "newest": Product.id.desc(),
        "price_asc": Product.price.asc(),
        "price_desc": Product.price.desc(),
    }[sort]
    items = db.scalars(stmt.order_by(order).limit(limit).offset(offset)).all()
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: DB):
    product = db.get(Product, product_id)
    if not product or not product.is_active:
        raise HTTPException(404, "Product not found")
    return product


@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(data: ProductCreate, db: DB, _: AdminUser):
    if data.category_id and not db.get(Category, data.category_id):
        raise HTTPException(400, "Unknown category_id")
    product = Product(**data.model_dump())
    db.add(product)
    db.commit()
    return product


@router.patch("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: int, data: ProductUpdate, db: DB, _: AdminUser):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Product not found")
    changes = data.model_dump(exclude_unset=True)
    if changes.get("category_id") and not db.get(Category, changes["category_id"]):
        raise HTTPException(400, "Unknown category_id")
    for key, value in changes.items():
        setattr(product, key, value)
    db.commit()
    return product


@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, db: DB, _: AdminUser):
    """Soft delete, so past orders keep a valid reference."""
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Product not found")
    product.is_active = False
    db.commit()
