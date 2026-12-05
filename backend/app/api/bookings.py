from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.models.booking import Booking
from app.schemas.booking import BookingCreate, BookingOut
from app.services.booking_service import create_pending_booking
from app.api.chat import sessions

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


def booking_output(booking: Booking):
    return {
        "booking_reference": booking.booking_reference,
        "room_id": booking.room_id,
        "room_name": booking.room.name,
        "customer_name": booking.customer_name,
        "customer_email": booking.customer_email,
        "customer_phone": booking.customer_phone,
        "purpose": booking.purpose,
        "attendees": booking.attendees,
        "start_at": booking.start_at,
        "end_at": booking.end_at,
        "total_amount": float(booking.total_amount),
        "status": booking.status,
        "hold_expires_at": booking.hold_expires_at,
    }


@router.post("", response_model=BookingOut)
def create_booking(payload: BookingCreate, db: Session = Depends(get_db)):
    if not payload.confirmed:
        raise HTTPException(400, "Explicit booking confirmation is required")
    state = sessions.get(payload.session_id)
    if not state or not state.get("requirements"):
        raise HTTPException(400, "No booking requirements found for this session")
    requirements = state["requirements"]
    if requirements.date is None or requirements.start_time is None or requirements.duration_minutes is None:
        raise HTTPException(400, "Missing booking date, start time, or duration")

    zone = ZoneInfo(settings.timezone)
    start_naive = datetime.combine(requirements.date, requirements.start_time)
    start = start_naive.replace(tzinfo=zone)
    from datetime import timedelta
    end = start + timedelta(minutes=requirements.duration_minutes)
    if start.astimezone(timezone.utc) <= datetime.now(timezone.utc):
        raise HTTPException(400, "Cannot book a date or time in the past")

    try:
        booking = create_pending_booking(
            db, payload.room_id, payload.customer_name, payload.customer_email,
            payload.customer_phone, requirements.purpose, requirements.attendees or 1,
            start, end,
        )
    except ValueError as exc:
        raise HTTPException(409 if "available" in str(exc) else 400, str(exc))
    state["booking_action_status"] = "pending_payment"
    return booking_output(booking)


@router.get("/{booking_reference}", response_model=BookingOut)
def get_booking(booking_reference: str, db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.booking_reference == booking_reference).first()
    if not booking:
        raise HTTPException(404, "Booking not found")
    return booking_output(booking)


@router.post("/{booking_reference}/demo-payment", response_model=BookingOut)
def demo_payment(booking_reference: str, db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.booking_reference == booking_reference).with_for_update().first()
    if not booking:
        raise HTTPException(404, "Booking not found")
    now = datetime.now(timezone.utc)
    if booking.status == "expired":
        raise HTTPException(400, "This booking has expired")
    if booking.status == "cancelled":
        raise HTTPException(400, "This booking has been cancelled")
    if booking.status == "confirmed":
        return booking_output(booking)
    hold = booking.hold_expires_at
    if hold.tzinfo is None:
        hold = hold.replace(tzinfo=timezone.utc)
    if now >= hold:
        booking.status = "expired"
        db.commit()
        raise HTTPException(410, "The booking hold has expired")
    booking.status = "confirmed"
    db.commit()
    db.refresh(booking)
    return booking_output(booking)
