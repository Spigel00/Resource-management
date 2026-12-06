import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.schemas.chat import ChatRequest, ChatResponse, Requirements
from app.services.chat_service import fallback_extract, merge_requirements, missing_requirements
from app.agent.extraction import extract_requirements
from app.agent.orchestrator import run_agent
from app.agent.state import WorkflowState, new_conversation_state
from app.services.decision_service import decide_rooms
from app.services.matching_service import search_rooms

router = APIRouter(prefix="/api", tags=["chat"])
sessions: dict[str, dict] = {}


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    zone = ZoneInfo(settings.timezone)
    now = datetime.now(zone)
    if payload.message.strip().lower() in ("/cancel", "cancel", "cancel booking"):
        sessions[payload.session_id] = new_conversation_state(Requirements())
        state = sessions[payload.session_id]
        state["history"] = [{"role": "assistant", "content": "Booking conversation cancelled."}]
        return ChatResponse(
            assistant_response="Booking conversation cancelled.",
            structured_requirements=Requirements(),
            clarification_required=False,
            booking_action_status="cancelled",
            workflow_state=WorkflowState.CANCELLED.value,
        )
    else:
        state = sessions.setdefault(payload.session_id, new_conversation_state(Requirements()))
    state.setdefault("workflow_state", WorkflowState.COLLECTING_REQUIREMENTS)
    state["history"].append({"role": "user", "content": payload.message})
    previous = state["requirements"]

    normalized_selection = payload.message.lower()
    selection_match_index = None
    if state.get("recommendations"):
        numeric_room = re.search(r"\b(?:room|option)\s*(\d+)\b", normalized_selection)
        if numeric_room:
            requested_id = int(numeric_room.group(1))
            selection_match_index = next((index for index, room in enumerate(state["recommendations"])
                                          if room.id == requested_id), None)
        if selection_match_index is None:
            for index, room in enumerate(state["recommendations"]):
                if room.name.lower() in normalized_selection:
                    selection_match_index = index
                    break
        if selection_match_index is None:
            for ordinal, index in (("first", 0), ("1st", 0), ("second", 1), ("2nd", 1),
                                   ("third", 2), ("3rd", 2)):
                if ordinal in normalized_selection:
                    selection_match_index = index
                    break

    if selection_match_index is not None and state.get("recommendations"):
        if 0 <= selection_match_index < len(state["recommendations"]):
            selected = state["recommendations"][selection_match_index]
            state["selected_room_id"] = selected.id
            state["primary_room_id"] = selected.id
            state["workflow_state"] = WorkflowState.AWAITING_USER_APPROVAL
            state["approval_confirmed"] = False
            state["history"].append({"role": "assistant", "content": f"You selected {selected.name}."})
            return ChatResponse(
                assistant_response=f"Everything is ready. Shall I reserve {selected.name} and prepare your checkout? First confirm the final summary and enter customer details.",
                structured_requirements=previous,
                clarification_required=False,
                suggested_rooms=state["recommendations"],
                match_explanations=[selected.explanation],
                booking_action_status="awaiting_contact_details",
                workflow_state=WorkflowState.AWAITING_USER_APPROVAL.value,
            )

    llm_extracted = await extract_requirements(payload.message, previous, state["history"])
    fallback = fallback_extract(payload.message, now)
    requirements = merge_requirements(previous, llm_extracted)
    requirements = merge_requirements(requirements, fallback)

    current_message = payload.message.lower()
    has_explicit_ampm = bool(re.search(r"\b(?:am|pm)\b", current_message))
    has_explicit_colon_time = bool(re.search(r"\b\d{1,2}:\d{2}\b", current_message))
    if not has_explicit_ampm and not has_explicit_colon_time:
        requirements.start_time = previous.start_time

    ambiguous_clock = re.search(r"\b(?:around|about|approximately|at)\s*(\d{1,2})(?:\s*[:.]\s*(\d{2}))?\b", payload.message.lower())
    if ambiguous_clock and not re.search(r"\b(am|pm)\b", payload.message.lower()):
        requirements.start_time = None

    correction_text = payload.message.lower()
    if any(phrase in correction_text for phrase in ("don't need", "do not need", "remove", "no longer need", "optional")):
        for resource in ("microphone", "projector", "whiteboard", "video conferencing equipment", "conference audio system", "wi-fi"):
            if resource in correction_text:
                requirements.required_resources = [item for item in requirements.required_resources if item.lower() != resource]
                if resource not in requirements.preferred_resources:
                    requirements.preferred_resources.append(resource.title())

    constraint_fingerprint = (requirements.attendees, requirements.date, requirements.start_time,
                              requirements.duration_minutes, tuple(requirements.required_resources),
                              tuple(requirements.preferred_resources), requirements.preferred_location,
                              requirements.budget)
    if state.get("proposal_fingerprint") != constraint_fingerprint:
        state["recommendations"] = []
        state["selected_room_id"] = None
        state["primary_room_id"] = None
        state["approval_confirmed"] = False
        state["proposal_fingerprint"] = constraint_fingerprint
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
        numeric_room = re.search(r"\b(?:room|option)\s*(\d+)\b", normalized_message)
        if numeric_room:
            requested_id = int(numeric_room.group(1))
            for index, recommendation in enumerate(state["recommendations"]):
                if recommendation.id == requested_id:
                    selection_match_index = index
                    break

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
            state["workflow_state"] = WorkflowState.AWAITING_USER_APPROVAL
            state["approval_confirmed"] = False
            state["primary_room_id"] = selected.id
            state["history"].append({"role": "assistant", "content": f"You selected {selected.name}."})
            return ChatResponse(
                assistant_response=f"Everything is ready. Shall I reserve {selected.name} and prepare your checkout? First confirm the final summary and enter customer details.",
                structured_requirements=requirements,
                clarification_required=False,
                suggested_rooms=state["recommendations"],
                match_explanations=[selected.explanation],
                booking_action_status="awaiting_contact_details",
                agent_trace=[],
                workflow_state=WorkflowState.AWAITING_USER_APPROVAL.value,
            )

    missing = missing_requirements(requirements)
    if missing:
        agent_text, agent_trace = await run_agent(db, payload.message, requirements, state["history"], allow_tools=False, missing_fields=missing)
        trace_has_search = any(item.get("event") == "tool_call" and item.get("tool") == "search_rooms" for item in agent_trace)
        if trace_has_search:
            agent_text = "Please provide the missing booking details before I search availability."
        return ChatResponse(
            assistant_response=agent_text if agent_text else "Could you confirm " + ", ".join(missing) + "?",
            structured_requirements=requirements,
            clarification_required=True,
            booking_action_status="needs_clarification",
            agent_trace=agent_trace,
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

    agent_text, agent_trace = await run_agent(db, payload.message, requirements, state["history"])
    tool_results = [item for item in agent_trace if item.get("event") == "tool_result" and item.get("tool") == "search_rooms"]
    suggested = []
    if tool_results:
        for room_data in tool_results[-1].get("result", []):
            try:
                suggested.append(SuggestedRoom(**room_data))
            except Exception:
                continue
    if not suggested:
        # Deterministic fallback is limited to Ollama/tooling failure; database matching is still Python-controlled.
        suggested = search_rooms(db, requirements, start, end)
    primary, alternatives = decide_rooms(suggested, requirements, start, end)
    if primary:
        agent_trace.append({
            "event": "deterministic_availability_check",
            "source": "backend",
            "room_id": primary.room.id,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "result": "validated_by_matching_engine",
        })
    state["recommendations"] = suggested
    state["primary_room_id"] = primary.room.id if primary else None
    state["workflow_state"] = WorkflowState.PROPOSAL_READY
    if not suggested:
        return ChatResponse(
            assistant_response="I could not find a room that meets all mandatory requirements and availability for that time. Try a different time, duration, or facility.",
            structured_requirements=requirements,
            clarification_required=False,
            suggested_rooms=[],
            match_explanations=["No exact database match was available."],
            booking_action_status="no_matches",
        )

    ranked_rooms = [primary.room.model_copy(update={
        "estimated_total_cost": round(primary.room.price_per_hour * (requirements.duration_minutes or 60) / 60, 2),
        "availability_status": "available",
    })] + [item.room.model_copy(update={
        "estimated_total_cost": round(item.room.price_per_hour * (requirements.duration_minutes or 60) / 60, 2),
        "availability_status": "available",
    }) for item in alternatives]
    state["recommendations"] = ranked_rooms

    duration_hours = requirements.duration_minutes / 60
    primary_room = ranked_rooms[0]
    primary_total = round(primary_room.price_per_hour * duration_hours, 2)
    assistant_lines = [
        "I've evaluated the available rooms and selected the strongest feasible match.",
        "",
        f"**Primary recommendation:** {primary_room.name}",
        f"**Why this room:** {primary_room.explanation}",
        f"**Availability:** Available for the full requested interval.",
        f"**Estimated total:** ₹{primary_total:,.2f} for {duration_hours:g} hour(s)",
    ]
    if ranked_rooms[1:3]:
        assistant_lines.extend(["", "**Alternatives:**"])
        for alternative in ranked_rooms[1:3]:
            alternative_total = round(alternative.price_per_hour * duration_hours, 2)
            assistant_lines.append(
                f"- **{alternative.name}** - ₹{alternative_total:,.2f} total; "
                f"{alternative.capacity} people; {alternative.location}"
            )
    assistant_lines.extend(["", "Please verify the booking summary before I reserve this room."])
    assistant_response = "\n".join(assistant_lines)
    return ChatResponse(
        assistant_response=assistant_response,
        structured_requirements=requirements,
        clarification_required=False,
        suggested_rooms=ranked_rooms,
        match_explanations=[room.explanation for room in ranked_rooms],
        booking_action_status="recommendations_ready",
        agent_trace=agent_trace,
        workflow_state=WorkflowState.PROPOSAL_READY.value,
        primary_recommendation=ranked_rooms[0] if ranked_rooms else None,
        alternatives=ranked_rooms[1:3],
        decision_summary=primary.explanation if primary else "No feasible recommendation was found.",
    )
