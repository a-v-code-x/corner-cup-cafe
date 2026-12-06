import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

PHONE_RE = re.compile(r"^[+\d\s\-()]{7,25}$")


class ContactMessageCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=140)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=30)
    message: str = Field(..., min_length=5, max_length=2000)
    website: Optional[str] = Field(default=None, max_length=200)  # Honeypot anti-spam field

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Please enter your name")
        return cleaned

    @field_validator("email", "phone", mode="before")
    @classmethod
    def empty_to_none(cls, v: object) -> object:
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        digits = re.sub(r"\D", "", cleaned)
        if not PHONE_RE.match(cleaned) or len(digits) < 7 or len(digits) > 15:
            raise ValueError("Please enter a valid phone number")
        return cleaned

    @field_validator("message")
    @classmethod
    def clean_message(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 5:
            raise ValueError("Please enter a short message (at least 5 characters)")
        return cleaned

    @model_validator(mode="after")
    def require_email_or_phone(self) -> "ContactMessageCreate":
        if not self.email and not self.phone:
            raise ValueError("Please provide either an email address or a phone number so we can reply")
        return self


class ContactMessageCreatedResponse(BaseModel):
    message: str
    message_id: int


class ContactMessageUpdate(BaseModel):
    is_read: bool


class ContactMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    message: str
    is_read: bool
    created_at: datetime
