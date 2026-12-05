from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class BookingCreate(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    room_id: int
    customer_name: str = Field(min_length=2, max_length=150)
    customer_email: EmailStr
    customer_phone: str = Field(pattern=r"^[+]?[0-9 ()-]{7,30}$")
    confirmed: bool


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
