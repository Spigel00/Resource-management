from enum import Enum


class WorkflowState(str, Enum):
    COLLECTING_REQUIREMENTS = "collecting_requirements"
    NEEDS_CLARIFICATION = "needs_clarification"
    SEARCHING_RESOURCES = "searching_resources"
    EVALUATING_CANDIDATES = "evaluating_candidates"
    PROPOSAL_READY = "proposal_ready"
    AWAITING_USER_APPROVAL = "awaiting_user_approval"
    COLLECTING_CONTACT_DETAILS = "collecting_contact_details"
    BOOKING_HOLD_CREATED = "booking_hold_created"
    CHECKOUT_READY = "checkout_ready"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


def new_conversation_state(requirements=None):
    return {
        "workflow_state": WorkflowState.COLLECTING_REQUIREMENTS,
        "requirements": requirements,
        "history": [],
        "recommendations": [],
        "primary_room_id": None,
        "selected_room_id": None,
        "proposal_fingerprint": None,
        "approval_confirmed": False,
        "contact": None,
    }
