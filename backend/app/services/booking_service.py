import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.booking import Booking
from app.models import Room


def new_reference() -> str:
    return "RM-" + secrets.token_hex(5).upper()


def active_conflict(db: Session, room_id: int, start_at: datetime, end_at: datetime) -> Booking | None:
    now = datetime.now(timezone.utc)
    return db.execute(select(Booking).where(
        Booking.room_id == room_id,
        or_(Booking.status == "confirmed", Booking.status == "pending_payment"),
        Booking.start_at < end_at,
        Booking.end_at > start_at,
        or_(Booking.status == "confirmed", Booking.hold_expires_at > now),
    ).with_for_update()).scalars().first()


def create_pending_booking(db: Session, room_id: int, customer_name: str, customer_email: str,
                          customer_phone: str, purpose: str | None, attendees: int,
                          start_at: datetime, end_at: datetime) -> Booking:
    if db.bind.dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(:room_id)"), {"room_id": room_id})

    room = db.query(Room).filter(Room.id == room_id, Room.is_active == True).first()
    if not room:
        raise ValueError("Room not found")
    if room.capacity < attendees:
        raise ValueError("Room does not have enough capacity")
    if active_conflict(db, room_id, start_at, end_at):
        raise ValueError("Room is no longer available for the selected time")

    local_start = start_at.time().replace(tzinfo=None)
    local_end = end_at.time().replace(tzinfo=None)
    if local_start < room.opening_time or local_end > room.closing_time:
        raise ValueError("The selected time is outside room operating hours")

    hours = Decimal(str((end_at - start_at).total_seconds() / 3600))
    amount = (Decimal(str(room.price_per_hour)) * hours).quantize(Decimal("0.01"))
    now = datetime.now(timezone.utc)
    booking = Booking(
        booking_reference=new_reference(), room_id=room_id,
        customer_name=customer_name, customer_email=customer_email,
        customer_phone=customer_phone, purpose=purpose, attendees=attendees,
        start_at=start_at, end_at=end_at, total_amount=amount,
        status="pending_payment", hold_expires_at=now + timedelta(minutes=settings.hold_minutes),
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking
