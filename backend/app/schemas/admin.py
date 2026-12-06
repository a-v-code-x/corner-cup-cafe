from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=256)


class AdminProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    is_active: bool
    created_at: datetime


class AdminDashboardSummary(BaseModel):
    menu_items_count: int
    active_categories_count: int
    pending_reservations_count: int
    confirmed_reservations_count: int
    unread_messages_count: int
