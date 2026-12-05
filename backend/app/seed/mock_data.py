from datetime import time
from sqlalchemy.orm import Session
from app.models import Room, Resource

RESOURCE_DATA = [
    ("Projector", "A/V", "High-resolution projector"),
    ("Microphone", "Audio", "Wireless meeting microphone"),
    ("Whiteboard", "Collaboration", "Writing whiteboard"),
    ("Air Conditioning", "Comfort", "Climate-controlled room"),
    ("Wi-Fi", "Connectivity", "Dedicated wireless internet"),
    ("Conference Audio System", "Audio", "Conference speaker system"),
    ("Video Conferencing Equipment", "A/V", "Camera and conferencing system"),
]

ROOM_DATA = [
    ("Small Meeting Room", "A compact room for focused team discussions.", "North Wing - 2F", 6, 900, ["Projector", "Whiteboard", "Wi-Fi", "Air Conditioning"]),
    ("Executive Meeting Room", "A polished room for leadership and client meetings.", "East Tower - 5F", 12, 1800, ["Projector", "Microphone", "Whiteboard", "Wi-Fi", "Air Conditioning", "Video Conferencing Equipment"]),
    ("Conference Room", "A balanced room for department meetings and workshops.", "Central Block - 3F", 20, 2600, ["Projector", "Microphone", "Conference Audio System", "Whiteboard", "Wi-Fi", "Air Conditioning"]),
    ("Seminar Hall", "A large presentation venue with tiered seating.", "South Campus - GF", 50, 4200, ["Projector", "Microphone", "Conference Audio System", "Air Conditioning", "Wi-Fi"]),
    ("Training Hall", "A flexible hall designed for learning sessions.", "West Wing - 1F", 30, 3500, ["Projector", "Microphone", "Whiteboard", "Air Conditioning", "Wi-Fi", "Video Conferencing Equipment"]),
    ("Board Room", "An executive boardroom for formal discussions.", "East Tower - 6F", 15, 2400, ["Projector", "Microphone", "Conference Audio System", "Wi-Fi", "Air Conditioning"]),
    ("Video Conference Room", "A purpose-built room for remote collaboration.", "North Wing - 4F", 10, 1600, ["Projector", "Wi-Fi", "Air Conditioning", "Video Conferencing Equipment", "Conference Audio System"]),
    ("Multipurpose Hall", "A spacious configurable venue for large events.", "South Campus - 1F", 100, 6500, ["Projector", "Microphone", "Conference Audio System", "Whiteboard", "Air Conditioning", "Wi-Fi"]),
]


def seed_database(db: Session) -> None:
    if db.query(Resource).count() == 0:
        resources = {name: Resource(name=name, category=category, description=description) for name, category, description in RESOURCE_DATA}
        db.add_all(resources.values())
        db.flush()
    else:
        resources = {r.name: r for r in db.query(Resource).all()}

    if db.query(Room).count() == 0:
        for name, description, location, capacity, price, resource_names in ROOM_DATA:
            db.add(Room(name=name, description=description, location=location, capacity=capacity,
                        price_per_hour=price, opening_time=time(8, 0), closing_time=time(20, 0),
                        is_active=True, resources=[resources[n] for n in resource_names]))
    db.commit()
