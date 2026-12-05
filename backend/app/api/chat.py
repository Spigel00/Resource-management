import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.schemas.chat import ChatRequest, ChatResponse, Requirements
from app.services.chat_service import fallback_extract, merge_requirements, missing_requirements
from app.agent.orchestrator import extract_requirements
from app.services.matching_service import search_rooms

router = APIRouter(prefix="/api", tags=["chat"])
sessions: dict[str, dict] = {}


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    zone = ZoneInfo(settings.timezone)
    now = datetime.now(zone)
    state = sessions.setdefault(payload.session_id, {"requirements": Requirements(), "history": [], "recommendations": [], "selected_room_id": None})
    previous = state["requirements"]
    state["history"].append(payload.message)

    llm_extracted = await extract_requirements(payload.message, previous, state["history"])
    fallback = fallback_extract(payload.message, now)
    requirements = merge_requirements(previous, llm_extracted)
    requirements = merge_requirements(requirements, fallback)
    state["requirements"] = requirements

    # Follow-up room selection uses only the session's prior recommendations.
    selection_match = re.search(r"(?:second|2nd|two)|\b(?:room|option)\s*(\d)", payload.message.lower())
    selection_match_index = None
    if selection_match:
        ordinal = payload.message.lower()
        if "first" in ordinal or "1st" in ordinal or "option 1" in ordinal or "room 1" in ordinal:
            selection_match_index = 0
        elif "second" in ordinal or "2nd" in ordinal or "option 2" in ordinal or "room 2" in ordinal:
            selection_match_index = 1
        elif "third" in ordinal or "3rd" in ordinal or "option 3" in ordinal or "room 3" in ordinal:
            selection_match_index = 2
        elif selection_match.group(1):
            selection_match_index = int(selection_match.group(1)) - 1

    if state["recommendations"]:
        normalized_message = payload.message.lower()
        for recommendation in state["recommendations"]:
            if recommendation.name.lower() in normalized_message:
                selection_match_index = next(
                    (index for index, item in enumerate(state["recommendations"]) if item.id == recommendation.id),
                    None,
                )
                break

    if selection_match_index is not None and state["recommendations"]:
        if 0 <= selection_match_index < len(state["recommendations"]):
            selected = state["recommendations"][selection_match_index]
            state["selected_room_id"] = selected.id
            return ChatResponse(
                assistant_response=f"You selected {selected.name}. Please confirm and enter customer details to prepare the booking.",
                structured_requirements=requirements,
                clarification_required=False,
                suggested_rooms=state["recommendations"],
                match_explanations=[selected.explanation],
                booking_action_status="awaiting_contact_details",
            )

    missing = missing_requirements(requirements)
    if missing:
        return ChatResponse(
            assistant_response="Could you confirm " + ", ".join(missing) + "?",
            structured_requirements=requirements,
            clarification_required=True,
            booking_action_status="needs_clarification",
        )

    start = datetime.combine(requirements.date, requirements.start_time).replace(tzinfo=zone)
    end = start + timedelta(minutes=requirements.duration_minutes)
    if start.astimezone(timezone.utc) <= datetime.now(timezone.utc):
        return ChatResponse(
            assistant_response="That date or start time has already passed. Please choose a future date and time.",
            structured_requirements=requirements,
            clarification_required=True,
            booking_action_status="invalid_time",
        )

    suggested = search_rooms(db, requirements, start, end)
    state["recommendations"] = suggested
    if not suggested:
        return ChatResponse(
            assistant_response="I could not find a room that meets all mandatory requirements and availability for that time. Try a different time, duration, or facility.",
            structured_requirements=requirements,
            clarification_required=False,
            suggested_rooms=[],
            match_explanations=["No exact database match was available."],
            booking_action_status="no_matches",
        )

    names = ", ".join([f"{index + 1}. {room.name}" for index, room in enumerate(suggested[:5])])
    return ChatResponse(
        assistant_response=f"I found these suitable rooms: {names}. Tell me which one you want, for example 'the first room' or 'room 2'.",
        structured_requirements=requirements,
        clarification_required=False,
        suggested_rooms=suggested[:5],
        match_explanations=[room.explanation for room in suggested[:5]],
        booking_action_status="recommendations_ready",
    )
