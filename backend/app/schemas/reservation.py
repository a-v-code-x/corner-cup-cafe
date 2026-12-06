import re
from datetime import date, datetime, time
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

ReservationStatus = Literal["pending", "confirmed", "rejected", "completed"]

PHONE_RE = re.compile(r"^[+\d\s\-()]{7,25}$")


class ReservationCreate(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=140)
    phone: str = Field(..., min_length=7, max_length=30)
    email: Optional[EmailStr] = None
    reservation_date: date
    reservation_time: time
    guest_count: int = Field(..., ge=1, le=20)
    special_request: Optional[str] = Field(default=None, max_length=600)
    website: Optional[str] = Field(default=None, max_length=200)  # Honeypot anti-spam field

    @field_validator("customer_name")
    @classmethod
    def clean_customer_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Please enter your full name")
        return cleaned

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = v.strip()
        digits = re.sub(r"\D", "", cleaned)
        if not PHONE_RE.match(cleaned) or len(digits) < 7 or len(digits) > 15:
            raise ValueError("Please enter a valid phone number (7 to 15 digits)")
        return cleaned

    @field_validator("email", mode="before")
    @classmethod
    def empty_email_to_none(cls, v: object) -> object:
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator("special_request")
    @classmethod
    def clean_special_request(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned or None

    @model_validator(mode="after")
    def validate_future_date_time(self) -> "ReservationCreate":
        today = date.today()
        if self.reservation_date < today:
            raise ValueError("Reservation date cannot be in the past")
        if self.reservation_date == today:
            now_time = datetime.now().time()
            if self.reservation_time <= now_time:
                raise ValueError("Reservation time for today must be in the future")
        return self


class ReservationCreatedResponse(BaseModel):
    message: str
    reservation_id: int
    status: ReservationStatus


class ReservationUpdateStatus(BaseModel):
    status: ReservationStatus


class ReservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    phone: str
    email: Optional[str] = None
    reservation_date: date
    reservation_time: time
    guest_count: int
    special_request: Optional[str] = None
    status: ReservationStatus
    created_at: datetime
