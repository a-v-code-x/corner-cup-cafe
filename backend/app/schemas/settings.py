import re
from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


class OpeningHoursRow(BaseModel):
    days: str = Field(..., min_length=1, max_length=80)
    hours: str = Field(..., min_length=1, max_length=80)


class ThemeColors(BaseModel):
    accent: str = "#B8502A"
    accent_hover: str = "#963E1E"
    background: str = "#FAF7F2"
    surface: str = "#FFFFFF"
    text: str = "#231F1D"
    secondary: str = "#4E6B52"

    @field_validator("*")
    @classmethod
    def check_hex(cls, v: str) -> str:
        cleaned = v.strip()
        if not HEX_COLOR_RE.match(cleaned):
            raise ValueError("Colors must be valid 6-digit hex codes like #B8502A")
        return cleaned


class RestaurantSettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    business_name: str
    tagline: str
    logo_url: Optional[str] = None
    address: str
    map_url: str
    phone: str
    whatsapp_number: str
    email: str
    opening_hours: List[OpeningHoursRow]
    social_links: Dict[str, str]
    currency_symbol: str
    theme_colors: ThemeColors
    is_demo: bool
    demo_mode: bool = False
    updated_at: datetime


class RestaurantSettingsUpdate(BaseModel):
    business_name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    tagline: Optional[str] = Field(default=None, min_length=2, max_length=255)
    logo_url: Optional[str] = Field(default=None, max_length=500)
    address: Optional[str] = Field(default=None, min_length=5, max_length=400)
    map_url: Optional[str] = Field(default=None, max_length=500)
    phone: Optional[str] = Field(default=None, min_length=6, max_length=40)
    whatsapp_number: Optional[str] = Field(default=None, min_length=6, max_length=30)
    email: Optional[EmailStr] = None
    opening_hours: Optional[List[OpeningHoursRow]] = None
    social_links: Optional[Dict[str, str]] = None
    currency_symbol: Optional[str] = Field(default=None, min_length=1, max_length=10)
    theme_colors: Optional[ThemeColors] = None
    is_demo: Optional[bool] = None

    @field_validator("whatsapp_number")
    @classmethod
    def sanitize_whatsapp_digits(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        digits = re.sub(r"\D", "", v)
        if len(digits) < 7 or len(digits) > 15:
            raise ValueError("WhatsApp number must contain 7 to 15 digits in international format without +")
        return digits
