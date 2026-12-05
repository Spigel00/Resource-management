from datetime import datetime, time
import json
import httpx
from app.core.config import settings
from app.schemas.chat import Requirements


async def extract_requirements(message: str, previous: Requirements, session_history: list[str]) -> Requirements:
    prompt = f"""Extract booking requirements into strict JSON only.
Keys: purpose, attendees, date (YYYY-MM-DD or null), start_time (HH:MM or null), duration_minutes,
required_resources, preferred_resources, preferred_location, budget.
Resolve relative dates from context. No prose.
Previous requirements: {previous.model_dump_json()}
Recent messages: {session_history[-6:]}
New message: {message}"""
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.post(f"{settings.ollama_base_url}/api/generate", json={
                "model": settings.ollama_model,
                "prompt": prompt,
                "stream": False,
                "format": "json",
            })
            response.raise_for_status()
            data = json.loads(response.json()["response"])
            return Requirements(**data)
    except Exception:
        return Requirements()
