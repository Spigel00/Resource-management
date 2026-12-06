from datetime import datetime
from zoneinfo import ZoneInfo

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.core.config import settings
from app.models import Room
from app.schemas.chat import Requirements
from app.services.availability_service import is_room_available
from app.services.matching_service import search_rooms


class RoomSearchInput(BaseModel):
    requirements: Requirements


class AvailabilityInput(BaseModel):
    room_id: int
    start_datetime: str
    end_datetime: str


class RoomDetailsInput(BaseModel):
    room_id: int


def build_resource_tools(db):
    @tool("search_rooms", args_schema=RoomSearchInput)
    def search_rooms_tool(requirements: Requirements):
        """Search database rooms using a validated Requirements object supplied by session context."""
        start_at = end_at = None
        if requirements.date and requirements.start_time and requirements.duration_minutes:
            start_at = datetime.combine(requirements.date, requirements.start_time, tzinfo=ZoneInfo(settings.timezone))
            end_at = start_at + __import__("datetime").timedelta(minutes=requirements.duration_minutes)
        return [room.model_dump() for room in search_rooms(db, requirements, start_at, end_at)]

    @tool("check_room_availability", args_schema=AvailabilityInput)
    def check_availability(room_id: int, start_datetime: str, end_datetime: str):
        """Check confirmed bookings and active holds for an exact interval."""
        try:
            start = datetime.fromisoformat(start_datetime.replace("Z", "+00:00"))
            end = datetime.fromisoformat(end_datetime.replace("Z", "+00:00"))
        except ValueError:
            return {"available": False, "reason": "Invalid datetime"}
        return {"room_id": room_id, "available": is_room_available(db, room_id, start, end)}

    @tool("get_room_details", args_schema=RoomDetailsInput)
    def room_details(room_id: int):
        """Retrieve a real room and associated resource records."""
        room = db.query(Room).filter(Room.id == room_id, Room.is_active == True).first()
        if not room:
            return {"error": "Room not found"}
        return {
            "id": room.id,
            "name": room.name,
            "description": room.description,
            "location": room.location,
            "capacity": room.capacity,
            "price_per_hour": float(room.price_per_hour),
            "opening_time": room.opening_time.isoformat(),
            "closing_time": room.closing_time.isoformat(),
            "resources": [resource.name for resource in room.resources],
        }

    @tool("find_alternatives", args_schema=RoomSearchInput)
    def find_alternatives(requirements: Requirements):
        """Search alternatives while preserving mandatory capacity, resources, date, time, and duration."""
        relaxed = requirements.model_copy(update={"preferred_resources": [], "preferred_location": None, "budget": None,
                                                   "budget_type": None})
        return search_rooms_tool.invoke({"requirements": relaxed.model_dump()})

    return [search_rooms_tool, check_availability, room_details, find_alternatives]
