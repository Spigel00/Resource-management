from datetime import date, datetime, time
import re
from app.schemas.chat import Requirements


def merge_requirements(previous: Requirements, extracted: Requirements) -> Requirements:
    updates = {}
    for key, value in extracted.model_dump().items():
        if value not in (None, [], 0):
            updates[key] = value
    return previous.model_copy(update=updates)


def fallback_extract(message: str, now: datetime) -> Requirements:
    text = message.lower()
    result = Requirements()

    attendees = re.search(r"(?:for\s+)?(\d+)\s*(?:people|persons|attendees|members)", text)
    if attendees:
        result.attendees = int(attendees.group(1))

    if "tomorrow" in text:
        result.date = now.date().fromordinal(now.date().toordinal() + 1)

    duration = re.search(r"(?:for\s+)?(\d+(?:\.\d+)?)\s*(hours?|hrs)", text)
    if duration:
        result.duration_minutes = int(float(duration.group(1)) * 60)
    else:
        written_hours = re.search(r"(?:for\s+)?(one|two|three|four|five|six|seven|eight)\s*(hours?|hrs)", text)
        word_hours = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
        if written_hours:
            result.duration_minutes = word_hours[written_hours.group(1)] * 60

    clock = re.search(r"(?:at|from)?\s*(\d{1,2})(?:\s*[:.]\s*(\d{2}))?\s*(am|pm)", text)
    if clock:
        hour = int(clock.group(1))
        minute = int(clock.group(2) or 0)
        meridiem = clock.group(3)
        if meridiem == "pm" and hour != 12:
            hour += 12
        if meridiem == "am" and hour == 12:
            hour = 0
        result.start_time = time(hour, minute)

    for resource in ("projector", "microphone", "whiteboard", "air conditioning", "wi-fi", "conference audio system", "video conferencing equipment"):
        if resource in text:
            result.required_resources.append(resource.title())

    return result


def missing_requirements(requirements: Requirements) -> list[str]:
    missing = []
    if requirements.attendees is None:
        missing.append("how many people will attend")
    if requirements.date is None:
        missing.append("which date you need")
    if requirements.start_time is None:
        missing.append("the start time")
    if requirements.duration_minutes is None:
        missing.append("how long you need the room")
    return missing
