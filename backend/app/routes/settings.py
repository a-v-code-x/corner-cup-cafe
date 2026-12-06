from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.connection import get_db
from app.database.models import RestaurantSettings
from app.schemas.settings import OpeningHoursRow, RestaurantSettingsOut, ThemeColors

router = APIRouter(prefix="/settings", tags=["Settings"])


def serialize_settings(record: RestaurantSettings) -> RestaurantSettingsOut:
    app_cfg = get_settings()
    return RestaurantSettingsOut(
        business_name=record.business_name,
        tagline=record.tagline,
        logo_url=record.logo_url,
        address=record.address,
        map_url=record.map_url,
        phone=record.phone,
        whatsapp_number=record.whatsapp_number,
        email=record.email,
        opening_hours=[OpeningHoursRow(**row) for row in (record.opening_hours or [])],
        social_links=record.social_links or {},
        currency_symbol=record.currency_symbol,
        theme_colors=ThemeColors(**(record.theme_colors or {})),
        is_demo=record.is_demo,
        demo_mode=app_cfg.DEMO_MODE,
        updated_at=record.updated_at,
    )


@router.get("", response_model=RestaurantSettingsOut)
def get_public_settings(db: Session = Depends(get_db)) -> RestaurantSettingsOut:
    """Return active restaurant branding, contact details, hours, and theme colours."""
    record = db.query(RestaurantSettings).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Restaurant settings not configured",
        )
    return serialize_settings(record)
