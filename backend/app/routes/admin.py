from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.database.models import (
    AdminUser,
    ContactMessage,
    MenuCategory,
    MenuItem,
    Reservation,
    RestaurantSettings,
)
from app.dependencies.authentication import get_current_admin
from app.routes.menu import serialize_menu_item
from app.routes.settings import serialize_settings
from app.schemas.admin import AdminDashboardSummary, AdminProfileOut
from app.schemas.contact import ContactMessageOut, ContactMessageUpdate
from app.schemas.menu import (
    MenuCategoryCreate,
    MenuCategoryOut,
    MenuCategoryUpdate,
    MenuItemCreate,
    MenuItemOut,
    MenuItemUpdate,
)
from app.schemas.reservation import ReservationOut, ReservationStatus, ReservationUpdateStatus
from app.schemas.settings import RestaurantSettingsOut, RestaurantSettingsUpdate
from app.services.image_service import save_uploaded_image

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(get_current_admin)],
)


@router.get("/me", response_model=AdminProfileOut)
def get_admin_me(admin: AdminUser = Depends(get_current_admin)) -> AdminProfileOut:
    return AdminProfileOut.model_validate(admin)


@router.get("/dashboard", response_model=AdminDashboardSummary)
def get_dashboard_summary(db: Session = Depends(get_db)) -> AdminDashboardSummary:
    return AdminDashboardSummary(
        menu_items_count=db.query(MenuItem).count(),
        active_categories_count=db.query(MenuCategory).filter(MenuCategory.is_active.is_(True)).count(),
        pending_reservations_count=db.query(Reservation).filter(Reservation.status == "pending").count(),
        confirmed_reservations_count=db.query(Reservation).filter(Reservation.status == "confirmed").count(),
        unread_messages_count=db.query(ContactMessage).filter(ContactMessage.is_read.is_(False)).count(),
    )


# --- Categories ---

@router.get("/categories", response_model=List[MenuCategoryOut])
def admin_list_categories(db: Session = Depends(get_db)) -> List[MenuCategoryOut]:
    rows = (
        db.query(MenuCategory, func.count(MenuItem.id).label("item_count"))
        .outerjoin(MenuItem, MenuItem.category_id == MenuCategory.id)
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


@router.post("/categories", response_model=MenuCategoryOut, status_code=status.HTTP_201_CREATED)
def admin_create_category(
    payload: MenuCategoryCreate,
    db: Session = Depends(get_db),
) -> MenuCategoryOut:
    existing = (
        db.query(MenuCategory)
        .filter(func.lower(MenuCategory.name) == payload.name.lower())
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A category with this name already exists",
        )
    category = MenuCategory(
        name=payload.name,
        display_order=payload.display_order,
        is_active=payload.is_active,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return MenuCategoryOut(
        id=category.id,
        name=category.name,
        display_order=category.display_order,
        is_active=category.is_active,
        item_count=0,
    )


@router.patch("/categories/{category_id}", response_model=MenuCategoryOut)
def admin_update_category(
    category_id: int,
    payload: MenuCategoryUpdate,
    db: Session = Depends(get_db),
) -> MenuCategoryOut:
    category = db.query(MenuCategory).filter(MenuCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")

    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates:
        duplicate = (
            db.query(MenuCategory)
            .filter(func.lower(MenuCategory.name) == updates["name"].lower(), MenuCategory.id != category_id)
            .first()
        )
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another category already uses this name",
            )

    for key, value in updates.items():
        setattr(category, key, value)

    db.commit()
    db.refresh(category)
    item_count = db.query(MenuItem).filter(MenuItem.category_id == category.id).count()
    return MenuCategoryOut(
        id=category.id,
        name=category.name,
        display_order=category.display_order,
        is_active=category.is_active,
        item_count=item_count,
    )


@router.delete("/categories/{category_id}")
def admin_delete_category(category_id: int, db: Session = Depends(get_db)) -> dict:
    category = db.query(MenuCategory).filter(MenuCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")

    item_count = db.query(MenuItem).filter(MenuItem.category_id == category_id).count()
    if item_count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a category that still contains menu items. Reassign or delete those items first.",
        )

    try:
        db.delete(category)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category is still referenced by menu items.",
        )
    return {"message": "Category deleted"}


# --- Menu Items ---

@router.get("/menu", response_model=List[MenuItemOut])
def admin_list_menu_items(
    category_id: Optional[int] = Query(default=None, gt=0),
    db: Session = Depends(get_db),
) -> List[MenuItemOut]:
    query = (
        db.query(MenuItem)
        .join(MenuCategory, MenuItem.category_id == MenuCategory.id)
        .options(joinedload(MenuItem.category))
    )
    if category_id is not None:
        query = query.filter(MenuItem.category_id == category_id)
    items = query.order_by(
        MenuCategory.display_order.asc(),
        MenuItem.display_order.asc(),
        MenuItem.id.asc(),
    ).all()
    return [serialize_menu_item(item) for item in items]


@router.post("/menu", response_model=MenuItemOut, status_code=status.HTTP_201_CREATED)
def admin_create_menu_item(
    payload: MenuItemCreate,
    db: Session = Depends(get_db),
) -> MenuItemOut:
    category = db.query(MenuCategory).filter(MenuCategory.id == payload.category_id).first()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected category not found")

    item = MenuItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    item.category = category
    return serialize_menu_item(item)


@router.patch("/menu/{item_id}", response_model=MenuItemOut)
def admin_update_menu_item(
    item_id: int,
    payload: MenuItemUpdate,
    db: Session = Depends(get_db),
) -> MenuItemOut:
    item = (
        db.query(MenuItem)
        .options(joinedload(MenuItem.category))
        .filter(MenuItem.id == item_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")

    updates = payload.model_dump(exclude_unset=True)
    if "category_id" in updates:
        cat = db.query(MenuCategory).filter(MenuCategory.id == updates["category_id"]).first()
        if not cat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target category not found")

    for key, value in updates.items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)
    item = db.query(MenuItem).options(joinedload(MenuItem.category)).filter(MenuItem.id == item_id).first()
    return serialize_menu_item(item)


@router.delete("/menu/{item_id}")
def admin_delete_menu_item(item_id: int, db: Session = Depends(get_db)) -> dict:
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    db.delete(item)
    db.commit()
    return {"message": "Menu item deleted"}


@router.post("/upload-image")
async def admin_upload_image(file: UploadFile = File(...)) -> dict:
    image_url = await save_uploaded_image(file)
    return {"image_url": image_url}


# --- Reservations ---

@router.get("/reservations", response_model=List[ReservationOut])
def admin_list_reservations(
    status_filter: Optional[ReservationStatus] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> List[ReservationOut]:
    query = db.query(Reservation)
    if status_filter is not None:
        query = query.filter(Reservation.status == status_filter)
    rows = query.order_by(
        Reservation.reservation_date.asc(),
        Reservation.reservation_time.asc(),
        Reservation.id.desc(),
    ).all()
    return [ReservationOut.model_validate(row) for row in rows]


@router.patch("/reservations/{reservation_id}", response_model=ReservationOut)
def admin_update_reservation_status(
    reservation_id: int,
    payload: ReservationUpdateStatus,
    db: Session = Depends(get_db),
) -> ReservationOut:
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reservation not found")

    reservation.status = payload.status
    db.commit()
    db.refresh(reservation)
    return ReservationOut.model_validate(reservation)


# --- Contact Messages ---

@router.get("/messages", response_model=List[ContactMessageOut])
def admin_list_messages(
    unread_only: Optional[bool] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[ContactMessageOut]:
    query = db.query(ContactMessage)
    if unread_only is True:
        query = query.filter(ContactMessage.is_read.is_(False))
    rows = query.order_by(ContactMessage.is_read.asc(), ContactMessage.created_at.desc()).all()
    return [ContactMessageOut.model_validate(row) for row in rows]


@router.patch("/messages/{message_id}", response_model=ContactMessageOut)
def admin_update_message_read_state(
    message_id: int,
    payload: ContactMessageUpdate,
    db: Session = Depends(get_db),
) -> ContactMessageOut:
    msg = db.query(ContactMessage).filter(ContactMessage.id == message_id).first()
    if not msg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact message not found")

    msg.is_read = payload.is_read
    db.commit()
    db.refresh(msg)
    return ContactMessageOut.model_validate(msg)


# --- Restaurant Settings ---

@router.patch("/settings", response_model=RestaurantSettingsOut)
def admin_update_settings(
    payload: RestaurantSettingsUpdate,
    db: Session = Depends(get_db),
) -> RestaurantSettingsOut:
    record = db.query(RestaurantSettings).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant settings record missing")

    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        if value is not None or key in {"logo_url", "map_url", "social_links"}:
            setattr(record, key, value)

    db.commit()
    db.refresh(record)
    return serialize_settings(record)
