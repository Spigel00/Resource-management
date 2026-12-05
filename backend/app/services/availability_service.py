from datetime import datetime
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.models.booking import Booking


def is_room_available(db: Session, room_id: int, start_at: datetime, end_at: datetime) -> bool:
    conflicts = db.execute(
        select(Booking.id).where(
            Booking.room_id == room_id,
            or_(Booking.status == "pending_payment", Booking.status == "confirmed"),
            Booking.start_at < end_at,
            Booking.end_at > start_at,
        )
    ).first()
    return conflicts is None
