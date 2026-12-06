from dataclasses import dataclass


WEIGHTS = {
    "preferred_resources": 30,
    "budget": 25,
    "location": 20,
    "capacity": 15,
    "value": 10,
}


@dataclass
class RankedRoom:
    room: object
    score: float
    explanation: str
    missing_preferences: list[str]


def rank_rooms(rooms, requirements, start_at=None, end_at=None):
    ranked = []
    hours = 1
    if start_at and end_at:
        hours = max((end_at - start_at).total_seconds() / 3600, 0.25)

    for room in rooms:
        missing_mandatory = []
        room_resources = {resource.lower() for resource in room.resources}
        missing_mandatory = [resource for resource in requirements.required_resources
                             if resource.lower() not in room_resources]
        if requirements.attendees and room.capacity < requirements.attendees:
            missing_mandatory.append("capacity")
        if missing_mandatory:
            continue

        preferred = requirements.preferred_resources or []
        missing_preferences = [resource for resource in preferred
                               if resource.lower() not in room_resources]
        preferred_score = WEIGHTS["preferred_resources"] * (
            1 - len(missing_preferences) / len(preferred)
        ) if preferred else WEIGHTS["preferred_resources"]

        budget_score = WEIGHTS["budget"]
        if requirements.budget:
            total_cost = float(room.price_per_hour) * hours
            if getattr(requirements, "budget_type", None) == "total":
                budget_score = WEIGHTS["budget"] if total_cost <= requirements.budget else 0
            else:
                budget_score = WEIGHTS["budget"] if float(room.price_per_hour) <= requirements.budget else 0

        location_score = WEIGHTS["location"]
        if requirements.preferred_location:
            location_score = WEIGHTS["location"] if requirements.preferred_location.lower() in room.location.lower() else 0

        if requirements.attendees:
            excess = room.capacity - requirements.attendees
            capacity_score = WEIGHTS["capacity"] * max(0, 1 - excess / max(room.capacity, 1))
        else:
            capacity_score = WEIGHTS["capacity"]

        all_prices = [float(item.price_per_hour) for item in rooms]
        max_price = max(all_prices) if all_prices else float(room.price_per_hour)
        min_price = min(all_prices) if all_prices else float(room.price_per_hour)
        spread = max(max_price - min_price, 1)
        value_score = WEIGHTS["value"] * (1 - (float(room.price_per_hour) - min_price) / spread)
        score = preferred_score + budget_score + location_score + capacity_score + value_score

        tradeoffs = []
        if missing_preferences:
            tradeoffs.append("Missing preferred: " + ", ".join(missing_preferences))
        if requirements.preferred_location and location_score == 0:
            tradeoffs.append("Location differs from preference")
        explanation = "All mandatory requirements pass."
        if tradeoffs:
            explanation += " " + "; ".join(tradeoffs) + "."

        ranked.append(RankedRoom(room, round(score, 2), explanation, missing_preferences))

    return sorted(ranked, key=lambda item: (-item.score, item.room.price_per_hour, item.room.capacity))
