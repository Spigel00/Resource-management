import argparse
import asyncio
import json

import httpx


async def main(message: str, session_id: str, api_base_url: str):
    payload = {"session_id": session_id, "message": message}
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(f"{api_base_url}/chat", json=payload)
        response.raise_for_status()
        data = response.json()

    print(json.dumps({
        "assistant_response": data["assistant_response"],
        "structured_requirements": data["structured_requirements"],
        "suggested_rooms": [
            {"id": room["id"], "name": room["name"], "estimated_total_cost": room.get("estimated_total_cost")}
            for room in data["suggested_rooms"]
        ],
        "primary_recommendation": data.get("primary_recommendation"),
        "alternatives": data.get("alternatives"),
        "decision_summary": data.get("decision_summary"),
        "agent_trace": data.get("agent_trace", []),
    }, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--message", default="I need a room for 12 people tomorrow at 10 AM for two hours with a microphone and projector")
    parser.add_argument("--session-id", default="agent-trace-live")
    parser.add_argument("--api-base-url", default="http://127.0.0.1:8000/api")
    args = parser.parse_args()
    asyncio.run(main(args.message, args.session_id, args.api_base_url))
