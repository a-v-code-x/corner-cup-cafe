from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.database.models import MenuCategory, MenuItem
from app.schemas.menu import MenuCategoryOut, MenuItemOut

router = APIRouter(prefix="/menu", tags=["Menu"])


def serialize_menu_item(item: MenuItem) -> MenuItemOut:
    return MenuItemOut(
        id=item.id,
        category_id=item.category_id,
        category_name=item.category.name if item.category else None,
        name=item.name,
        description=item.description,
        price=item.price,
        image_url=item.image_url,
        is_vegetarian=item.is_vegetarian,
        is_featured=item.is_featured,
        is_available=item.is_available,
        display_order=item.display_order,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


@router.get("/categories", response_model=List[MenuCategoryOut])
def list_active_categories(db: Session = Depends(get_db)) -> List[MenuCategoryOut]:
    """List active menu categories with counts of available menu items."""
    rows = (
        db.query(
            MenuCategory,
            func.count(MenuItem.id).label("item_count"),
        )
        .outerjoin(
            MenuItem,
            (MenuItem.category_id == MenuCategory.id) & (MenuItem.is_available.is_(True)),
        )
        .filter(MenuCategory.is_active.is_(True))
        .group_by(MenuCategory.id)
        .order_by(MenuCategory.display_order.asc(), MenuCategory.id.asc())
        .all()
    )
    return [
        MenuCategoryOut(
            id=cat.id,
            name=cat.name,
            display_order=cat.display_order,
            is_active=cat.is_active,
            item_count=count,
        )
        for cat, count in rows
    ]


@router.get("", response_model=List[MenuItemOut])
def list_public_menu(
    category_id: Optional[int] = Query(default=None, gt=0),
    featured: Optional[bool] = Query(default=None),
    vegetarian: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
) -> List[MenuItemOut]:
    """List available menu items belonging to active categories with optional filters."""
    query = (
        db.query(MenuItem)
        .join(MenuCategory, MenuItem.category_id == MenuCategory.id)
        .options(joinedload(MenuItem.category))
        .filter(MenuItem.is_available.is_(True), MenuCategory.is_active.is_(True))
    )

    if category_id is not None:
        query = query.filter(MenuItem.category_id == category_id)
    if featured is not None:
        query = query.filter(MenuItem.is_featured.is_(featured))
    if vegetarian is not None:
        query = query.filter(MenuItem.is_vegetarian.is_(vegetarian))
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                MenuItem.name.ilike(pattern),
                MenuItem.description.ilike(pattern),
            )
        )

    items = query.order_by(
        MenuCategory.display_order.asc(),
        MenuItem.display_order.asc(),
        MenuItem.id.asc(),
    ).all()
    return [serialize_menu_item(item) for item in items]


@router.get("/{item_id}", response_model=MenuItemOut)
def get_public_menu_item(item_id: int, db: Session = Depends(get_db)) -> MenuItemOut:
    """Return a single available menu item by ID."""
    item = (
        db.query(MenuItem)
        .join(MenuCategory, MenuItem.category_id == MenuCategory.id)
        .options(joinedload(MenuItem.category))
        .filter(
            MenuItem.id == item_id,
            MenuItem.is_available.is_(True),
            MenuCategory.is_active.is_(True),
        )
        .first()
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu item not found",
        )
    return serialize_menu_item(item)
