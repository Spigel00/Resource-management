from datetime import date as DateType, datetime, time as TimeType
from pydantic import BaseModel, EmailStr, Field


class BookingCreate(BaseModel):
    session_id: str | None = Field(default=None, min_length=1, max_length=100)
    room_id: int
    customer_name: str = Field(min_length=2, max_length=150)
    customer_email: EmailStr
    customer_phone: str = Field(pattern=r"^[+]?[0-9 ()-]{7,30}$")
    confirmed: bool
    approved_summary: bool = False
    booking_date: DateType | None = None
    start_time: TimeType | None = None
    duration_minutes: int | None = Field(default=None, ge=30)
    attendees: int | None = Field(default=None, ge=1)
    purpose: str | None = Field(default=None, max_length=500)


class BookingOut(BaseModel):
    booking_reference: str
    room_id: int
    room_name: str
    customer_name: str
    customer_email: str
    customer_phone: str
    purpose: str | None
    attendees: int
    start_at: datetime
    end_at: datetime
    total_amount: float
    status: str
    hold_expires_at: datetime

    model_config = {"from_attributes": True}
