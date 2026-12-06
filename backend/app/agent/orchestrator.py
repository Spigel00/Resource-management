import json
import logging

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_ollama import ChatOllama
from sqlalchemy.orm import Session

from app.agent.prompts import SYSTEM_AGENT_PROMPT, CLARIFICATION_PROMPT
from app.agent.tools.resource_tools import build_resource_tools
from app.core.config import settings
from app.schemas.chat import Requirements

logger = logging.getLogger("app.agent")


async def run_agent(db: Session, message: str, previous: Requirements,
                   history: list[dict], max_iterations: int = 5, allow_tools: bool = True,
                   conversation_state: dict | None = None, missing_fields: list[str] | None = None):
    trace = []
    logger.info("agent_invocation model=%s message_history=%s", settings.ollama_model, len(history))
    tools = build_resource_tools(db) if allow_tools else []
    model = ChatOllama(model=settings.ollama_model, base_url=settings.ollama_base_url, temperature=0)
    model = model.bind_tools(tools) if tools else model

    system_prompt = SYSTEM_AGENT_PROMPT
    if not allow_tools:
        system_prompt = CLARIFICATION_PROMPT.format(missing_fields=", ".join(missing_fields or []))
    messages = [SystemMessage(content=system_prompt)]
    for turn in history[-8:-1]:
        if turn["role"] == "assistant":
            messages.append(AIMessage(content=turn["content"]))
        else:
            messages.append(HumanMessage(content=turn["content"]))
    messages.append(HumanMessage(content=f"New message: {message}\nPreviously extracted requirements: {previous.model_dump_json()}"))

    tool_by_name = {item.name: item for item in tools}
    tool_call_count = 0

    for _ in range(max_iterations):
        response = await model.ainvoke(messages)
        tool_calls = getattr(response, "tool_calls", None) or []
        if not tool_calls:
            final_text = response.content if isinstance(response.content, str) else str(response.content)
            trace.append({"event": "final_response", "response": final_text})
            logger.info("agent_final_response tool_calls=%s", tool_call_count)
            return final_text, trace

        messages.append(response)
        for tool_call in tool_calls:
            tool_call_count += 1
            name = tool_call["name"]
            arguments = tool_call.get("args") or {}
            trace.append({"event": "tool_call", "source": "model", "tool": name, "arguments": arguments})
            logger.info("agent_tool_selected tool=%s arguments=%s", name, json.dumps(arguments, default=str))
            selected = tool_by_name.get(name)
            if selected is None:
                result = {"error": "Unknown tool"}
            else:
                logger.info("agent_tool_execution_started tool=%s", name)
                result = await selected.ainvoke(arguments)
                logger.info("agent_tool_execution_completed tool=%s result=%s", name, json.dumps(result, default=str))
            trace.append({"event": "tool_result", "tool": name, "result": result})
            messages.append(ToolMessage(content=json.dumps(result, default=str), tool_call_id=tool_call["id"]))

    trace.append({"event": "iteration_limit", "tool_calls": tool_call_count})
    logger.warning("agent_iteration_limit tool_calls=%s", tool_call_count)
    return "I could not complete the database lookup safely. Please provide the missing booking details.", trace
