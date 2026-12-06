from datetime import time
from sqlalchemy.orm import Session
from app.models import Room, Resource

RESOURCE_DATA = [
    ("Projector", "A/V", "High-resolution projector"), ("Projector Screen", "A/V", "Motorized projection screen"),
    ("Microphone", "Audio", "Wireless meeting microphone"), ("Conference Audio System", "Audio", "Conference speaker system"),
    ("Whiteboard", "Collaboration", "Writing whiteboard"), ("Glass Whiteboard", "Collaboration", "Glass writing surface"),
    ("Air Conditioning", "Comfort", "Climate-controlled room"), ("Wi-Fi", "Connectivity", "Dedicated wireless internet"),
    ("Video Conferencing Equipment", "A/V", "Camera and conferencing system"), ("Speakerphone", "Audio", "Table speakerphone"),
    ("Display Monitor", "A/V", "Large display monitor"), ("Document Camera", "A/V", "Live document presentation"),
    ("Recording Equipment", "Audio", "Session recording equipment"), ("Podcast Microphone", "Audio", "Studio microphone"),
    ("Ergonomic Chairs", "Furniture", "Adjustable chairs"), ("Standing Desk", "Furniture", "Standing workstation"),
    ("Lecture Podium", "Presentation", "Instructor podium"), ("Stage Lighting", "Events", "Adjustable stage lighting"),
    ("Catering Setup", "Hospitality", "Breakout catering area"), ("Wheelchair Access", "Accessibility", "Accessible entry and seating"),
]

ROOM_DATA = [
    ("Small Meeting Room", "Compact room for focused discussions.", "North Wing - 2F", 6, 900, 8, 20, ["Projector", "Whiteboard", "Wi-Fi", "Air Conditioning"]),
    ("Focus Pod", "Quiet room for two-person calls.", "North Wing - 3F", 4, 650, 7, 19, ["Display Monitor", "Wi-Fi", "Air Conditioning"]),
    ("Executive Meeting Room", "Polished room for leadership meetings.", "East Tower - 5F", 12, 1800, 8, 20, ["Projector", "Microphone", "Whiteboard", "Wi-Fi", "Air Conditioning", "Video Conferencing Equipment"]),
    ("Conference Room", "Department meetings and workshops.", "Central Block - 3F", 20, 2600, 8, 21, ["Projector", "Microphone", "Conference Audio System", "Whiteboard", "Wi-Fi", "Air Conditioning"]),
    ("Board Room", "Formal executive discussions.", "East Tower - 6F", 15, 2400, 8, 20, ["Projector", "Microphone", "Conference Audio System", "Wi-Fi", "Air Conditioning"]),
    ("Video Conference Room", "Purpose-built remote collaboration.", "North Wing - 4F", 10, 1600, 8, 22, ["Projector", "Wi-Fi", "Air Conditioning", "Video Conferencing Equipment", "Conference Audio System"]),
    ("Training Hall", "Flexible learning hall.", "West Wing - 1F", 30, 3500, 7, 21, ["Projector", "Microphone", "Whiteboard", "Air Conditioning", "Wi-Fi", "Video Conferencing Equipment"]),
    ("Seminar Hall", "Large presentation venue.", "South Campus - GF", 50, 4200, 8, 22, ["Projector", "Microphone", "Conference Audio System", "Air Conditioning", "Wi-Fi"]),
    ("Multipurpose Hall", "Large configurable event venue.", "South Campus - 1F", 100, 6500, 6, 23, ["Projector", "Microphone", "Conference Audio System", "Whiteboard", "Air Conditioning", "Wi-Fi"]),
    ("Workshop Studio", "Hands-on collaboration studio.", "West Wing - 2F", 18, 2200, 8, 20, ["Whiteboard", "Glass Whiteboard", "Wi-Fi", "Standing Desk"]),
    ("Innovation Lab", "Rapid ideation lab.", "West Wing - 3F", 24, 2800, 9, 20, ["Display Monitor", "Document Camera", "Whiteboard", "Wi-Fi", "Air Conditioning"]),
    ("Client Suite", "Private client meeting suite.", "East Tower - 4F", 8, 1500, 8, 19, ["Projector", "Speakerphone", "Wi-Fi", "Ergonomic Chairs"]),
    ("Podcast Booth", "Small recording booth.", "North Wing - 5F", 5, 1200, 10, 21, ["Podcast Microphone", "Recording Equipment", "Air Conditioning"]),
    ("Town Hall", "Organization-wide assembly hall.", "Central Block - GF", 180, 9000, 7, 23, ["Projector Screen", "Conference Audio System", "Stage Lighting", "Microphone", "Wheelchair Access"]),
    ("Auditorium", "Tiered auditorium.", "South Campus - 2F", 250, 12000, 7, 23, ["Projector Screen", "Lecture Podium", "Conference Audio System", "Stage Lighting", "Wheelchair Access"]),
    ("Media Studio", "Filming and media production.", "North Wing - 6F", 16, 3800, 9, 23, ["Recording Equipment", "Video Conferencing Equipment", "Stage Lighting", "Air Conditioning"]),
    ("Design Review Room", "Visual design review room.", "West Wing - 4F", 14, 2100, 8, 20, ["Display Monitor", "Projector", "Glass Whiteboard", "Wi-Fi"]),
    ("Strategy Room", "Long-form planning room.", "East Tower - 7F", 20, 2900, 8, 20, ["Projector", "Whiteboard", "Microphone", "Wi-Fi", "Air Conditioning"]),
    ("Assessment Room", "Interviews and assessments.", "Central Block - 2F", 10, 1400, 8, 19, ["Speakerphone", "Display Monitor", "Wi-Fi", "Air Conditioning"]),
    ("Accessibility Room", "Accessible meeting room.", "North Wing - GF", 12, 1700, 7, 21, ["Projector", "Microphone", "Wheelchair Access", "Air Conditioning"]),
    ("Catering Boardroom", "Boardroom with catering setup.", "East Tower - 8F", 22, 3100, 8, 22, ["Projector", "Microphone", "Catering Setup", "Wi-Fi", "Air Conditioning"]),
    ("Finance Review Room", "Confidential finance reviews.", "Central Block - 4F", 8, 1900, 8, 18, ["Display Monitor", "Projector", "Conference Audio System", "Air Conditioning"]),
    ("Legal Conference Suite", "Private legal and compliance meetings.", "East Tower - 9F", 16, 3200, 8, 20, ["Projector", "Microphone", "Conference Audio System", "Wi-Fi"]),
    ("Hybrid Classroom", "Instructor-led hybrid training.", "West Wing - GF", 40, 3900, 7, 21, ["Lecture Podium", "Projector Screen", "Microphone", "Video Conferencing Equipment", "Whiteboard"]),
    ("Hackathon Arena", "Large team engineering sprint space.", "West Wing - 5F", 80, 5800, 8, 23, ["Wi-Fi", "Display Monitor", "Whiteboard", "Catering Setup", "Air Conditioning"]),
    ("Board Overflow Room", "Secondary executive overflow space.", "East Tower - 3F", 18, 2300, 8, 20, ["Projector", "Conference Audio System", "Speakerphone", "Wi-Fi"]),
    ("Customer Workshop", "Customer co-design workshops.", "Central Block - 5F", 28, 3000, 8, 21, ["Whiteboard", "Glass Whiteboard", "Projector", "Catering Setup", "Wi-Fi"]),
    ("Evening Reception Hall", "Receptions and evening events.", "South Campus - 3F", 120, 7200, 12, 23, ["Stage Lighting", "Conference Audio System", "Catering Setup", "Wheelchair Access"]),
    ("Executive Briefing Room", "Briefings for senior leadership.", "East Tower - 10F", 10, 2200, 7, 19, ["Projector", "Microphone", "Video Conferencing Equipment", "Speakerphone", "Air Conditioning"]),
    ("Rooftop Terrace Conference", "Open-air evening conference terrace.", "South Campus - Roof", 60, 4800, 12, 23, ["Microphone", "Conference Audio System", "Projector Screen", "Catering Setup", "Wheelchair Access"]),
]


def seed_database(db: Session) -> None:
    resources = {r.name: r for r in db.query(Resource).all()}
    for name, category, description in RESOURCE_DATA:
        if name not in resources:
            resource = Resource(name=name, category=category, description=description)
            db.add(resource)
            db.flush()
            resources[name] = resource

    for name, description, location, capacity, price, opening, closing, resource_names in ROOM_DATA:
        room = db.query(Room).filter(Room.name == name).first()
        if room is None:
            db.add(Room(name=name, description=description, location=location, capacity=capacity,
                        price_per_hour=price, opening_time=time(opening), closing_time=time(closing),
                        is_active=True, resources=[resources[n] for n in resource_names]))
    db.commit()
