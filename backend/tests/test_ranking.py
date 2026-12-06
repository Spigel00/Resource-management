from datetime import datetime, timedelta

from app.schemas.chat import Requirements
from app.services.ranking_service import rank_rooms


class Resource:
    def __init__(self, name):
        self.name = name


class Room:
    def __init__(self, room_id, name, capacity, price, resources):
        self.id = room_id
        self.name = name
        self.capacity = capacity
        self.price_per_hour = price
        self.location = "East Tower - 5F"
        self.resources = resources


def test_hard_capacity_and_resource_constraints_run_before_ranking():
    rooms = [
        Room(1, "Too Small", 8, 900, ["Projector", "Microphone"]),
        Room(2, "Feasible", 12, 1800, ["Projector", "Microphone"]),
    ]
    requirements = Requirements(attendees=12, required_resources=["Projector", "Microphone"])
    ranked = rank_rooms(rooms, requirements)
    assert [item.room.name for item in ranked] == ["Feasible"]


def test_total_budget_uses_actual_duration():
    rooms = [Room(1, "Expensive", 12, 2000, ["Projector"]), Room(2, "Cheap", 12, 1200, ["Projector"])]
    requirements = Requirements(attendees=12, required_resources=["Projector"], budget=3500, budget_type="total")
    start = datetime(2099, 12, 20, 10, 0)
    ranked = rank_rooms(rooms, requirements, start, start + timedelta(hours=2))
    assert ranked[0].room.name == "Cheap"
