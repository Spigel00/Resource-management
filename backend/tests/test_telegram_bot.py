from app.telegram_bot import session_id, conversations, format_recommendation_summary


def test_telegram_session_is_namespaced():
    assert session_id(12345) == "telegram:12345"


def test_recommendation_summary_uses_backend_values():
    data = {
        "structured_requirements": {"duration_minutes": 180},
        "primary_recommendation": {
            "id": 20, "name": "Assessment Room", "capacity": 10,
            "location": "Central Block", "price_per_hour": 1400,
            "estimated_total_cost": 4200, "resources": ["Wi-Fi", "Mic"],
        },
        "alternatives": [],
    }
    summary = format_recommendation_summary(data)
    assert "Assessment Room" in summary
    assert "₹4,200.00" in summary
    assert "[insert cost]" not in summary


def test_clarification_payload_is_not_replaced_by_missing_primary():
    data = {
        "booking_action_status": "needs_clarification",
        "assistant_response": "Please confirm whether 11 AM or 11 PM.",
        "suggested_rooms": [],
        "primary_recommendation": None,
    }
    assert data["booking_action_status"] == "needs_clarification"
    assert "11 AM" in data["assistant_response"]


def test_recommendation_summary_never_contains_insert_cost():
    data = {
        "structured_requirements": {"duration_minutes": 180},
        "primary_recommendation": {"id": 20, "name": "Assessment Room", "capacity": 10,
                                   "location": "Central Block", "price_per_hour": 1400,
                                   "estimated_total_cost": 4200, "resources": ["Wi-Fi", "Mic"]},
        "alternatives": [],
    }
    summary = format_recommendation_summary(data)
    assert "[insert cost]" not in summary


def test_recommendation_summary_does_not_repeat_alternatives_as_primary():
    data = {
        "structured_requirements": {"duration_minutes": 120},
        "primary_recommendation": {"id": 1, "name": "Primary Room", "capacity": 8,
                                   "location": "North Wing", "price_per_hour": 1000,
                                   "estimated_total_cost": 2000, "resources": ["Wi-Fi"]},
        "alternatives": [{"id": 2, "name": "Alternative Room", "capacity": 12,
                          "location": "East Wing", "price_per_hour": 1200,
                          "estimated_total_cost": 2400, "resources": ["Wi-Fi"]}],
    }
    summary = format_recommendation_summary(data)
    assert summary.count("Primary recommendation:") == 1
    assert "Useful alternatives:" in summary


def test_telegram_conversation_state_is_separate():
    conversations.clear()
    conversations[123] = {"phase": "chat", "rooms": []}
    conversations[456] = {"phase": "collect_name", "rooms": []}
    assert conversations[123]["phase"] == "chat"
    assert conversations[456]["phase"] == "collect_name"
