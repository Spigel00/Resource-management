from datetime import datetime
from typing import List
from sqlalchemy.orm import Session
from app.models import Room
from app.schemas.chat import Requirements, SuggestedRoom
from app.services.availability_service import is_room_available


def search_rooms(db: Session, requirements: Requirements, start_at: datetime | None = None, end_at: datetime | None = None) -> List[SuggestedRoom]:
    rooms = db.query(Room).filter(Room.is_active == True).all()
    mandatory = [r.lower() for r in requirements.required_resources]
    preferred = [r.lower() for r in requirements.preferred_resources]
    results = []

    for room in rooms:
        if requirements.attendees and room.capacity < requirements.attendees:
            continue
        room_resources = [r.name for r in room.resources]
        resource_lookup = {r.lower(): r for r in room_resources}
        missing_mandatory = [r for r in mandatory if r not in resource_lookup]
        if missing_mandatory:
            continue

        if start_at and end_at:
            if not is_room_available(db, room.id, start_at, end_at):
                continue
            local_start = start_at.time().replace(tzinfo=None)
            local_end = end_at.time().replace(tzinfo=None)
            if local_start < room.opening_time or local_end > room.closing_time:
                continue

        missing_preferred = [r for r in preferred if r not in resource_lookup]
        location_ok = True
        if requirements.preferred_location:
            location_ok = requirements.preferred_location.lower() in room.location.lower()
        if requirements.budget and float(room.price_per_hour) > requirements.budget:
            location_ok = False

        if not missing_preferred and location_ok:
            category = "Exact Match"
            score = 100
            explanation = f"Capacity of {room.capacity} and all requested facilities are available."
        else:
            category = "Suitable Match"
            score = 82
            tradeoffs = []
            if missing_preferred:
                tradeoffs.append("missing: " + ", ".join(missing_preferred))
            if not location_ok:
                tradeoffs.append("outside the preferred location or budget")
            explanation = f"All mandatory needs are available. " + "; ".join(tradeoffs) + "."

        results.append(SuggestedRoom(
            id=room.id, name=room.name, description=room.description,
            location=room.location, capacity=room.capacity,
            price_per_hour=float(room.price_per_hour), resources=room_resources,
            match_category=category, score=score, explanation=explanation,
            missing_preferred=missing_preferred,
        ))

    results.sort(key=lambda r: (-r.score, r.price_per_hour, r.capacity))
    return results
