from langchain_core.tools import tool

from app.services.booking_service import create_pending_booking


def build_booking_tools(db, conversation_state):
    @tool("prepare_booking_hold")
    def prepare_booking_hold():
        """Prepare an approved booking hold using backend-validated session context."""
        if not conversation_state.get("approval_confirmed"):
            return {"error": "Explicit user approval is required before creating a booking hold"}
        if not conversation_state.get("selected_room_id"):
            return {"error": "A room has not been selected"}

        requirements = conversation_state.get("requirements")
        contact = conversation_state.get("contact")
        if requirements is None or contact is None:
            return {"error": "Complete requirements and contact details are required"}

        from datetime import datetime, timedelta
        from zoneinfo import ZoneInfo
        from app.core.config import settings

        zone = ZoneInfo(settings.timezone)
        start = datetime.combine(requirements.date, requirements.start_time).replace(tzinfo=zone)
        end = start + timedelta(minutes=requirements.duration_minutes)
        try:
            booking = create_pending_booking(
                db,
                conversation_state["selected_room_id"],
                contact["name"],
                contact["email"],
                contact["phone"],
                requirements.purpose,
                requirements.attendees or 1,
                start,
                end,
            )
        except ValueError as exc:
            return {"error": str(exc)}
        return {
            "booking_reference": booking.booking_reference,
            "checkout_url": f"/checkout/{booking.booking_reference}",
            "status": booking.status,
        }

    return [prepare_booking_hold]
