from datetime import datetime
from zoneinfo import ZoneInfo

from langchain_ollama import ChatOllama

from app.agent.prompts import EXTRACTION_PROMPT
from app.core.config import settings
from app.schemas.chat import Requirements
from app.services.chat_service import fallback_extract


async def extract_requirements(message: str, previous: Requirements, history: list[dict]):
    model = ChatOllama(model=settings.ollama_model, base_url=settings.ollama_base_url, temperature=0)
    prompt_history = "\n".join(f"{turn['role']}: {turn['content']}" for turn in history[-8:])
    prompt = EXTRACTION_PROMPT.format(
        timezone=settings.timezone,
        previous=previous.model_dump_json(),
        history=prompt_history,
        message=message,
    )
    try:
        extractor = model.with_structured_output(Requirements)
        extracted = await extractor.ainvoke(prompt)
        if isinstance(extracted, Requirements):
            return extracted
    except Exception:
        pass

    return fallback_extract(message, datetime.now(ZoneInfo(settings.timezone)))
