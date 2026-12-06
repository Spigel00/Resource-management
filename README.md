# Workspace Resource Booking

A local, agent-led corporate room booking platform built with React, TypeScript, Vite, FastAPI, SQLAlchemy, SQLite, Ollama, LangChain, and deterministic Python ranking.

## Prerequisites

- Python 3.10 or newer
- Node.js 20 or newer
- SQLite 3 (default local database)
- Ollama

## Repository structure

```text
backend/
  app/api/          REST routes
  app/agent/        Ollama extraction and controlled tools
  app/models/       SQLAlchemy models
  app/schemas/      Pydantic request and response models
  app/services/     Matching, availability, booking, and chat logic
  app/seed/         30-room, 20-resource additive mock catalogue
  tests/            Pytest API tests
frontend/
  src/              React chat, catalogue, and checkout UI
```

## SQLite local setup

PostgreSQL is optional for this local release. The application uses SQLite by default and does not require PostgreSQL installation or credentials.

Copy the environment template:

```bash
cd backend
cp .env.example .env
```

The default database URL in `backend/.env` is:

```text
DATABASE_URL=sqlite:///./dev_resource_booking.db
```

The application can also use PostgreSQL by replacing `DATABASE_URL` with a PostgreSQL URL. PostgreSQL is not required for local SQLite setup.

## Backend setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Alembic is the schema authority; normal startup does not create tables automatically. Run migrations, then synchronise additive demo inventory:

```bash
alembic upgrade head
python -m app.seed.seed_cli
```

Backend documentation is available at `http://127.0.0.1:8000/docs`.

## Ollama setup

```bash
ollama serve
ollama pull llama3.2:3b
```

Configure `OLLAMA_BASE_URL` and `OLLAMA_MODEL` in `backend/.env`. Ollama uses the configured local model; deterministic fallback extraction remains available if Ollama or model JSON output is unavailable.

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Vite normally serves the frontend at `http://localhost:5173`. If that port is occupied, Vite selects the next available port. API requests under `/api` are proxied to `http://127.0.0.1:8000`.

## Booking workflow

1. Describe the need naturally, for example:

   ```text
   I need a room for 12 people tomorrow with a microphone and projector.
   ```

2. Answer required clarification questions for the start time and duration.
3. Review the database-backed room recommendations.
4. Select a card or respond conversationally with `the first room`, `room 2`, or the room name.
5. Enter full name, email, and mobile number, then confirm the booking details.
6. The backend rechecks availability and creates an expiring pending-payment hold.
7. Review the summary at `/checkout/BOOKING_REFERENCE`.
8. Complete the clearly labelled demo payment action. No real money is collected.

## Tests

```bash
cd backend
source .venv/bin/activate
pytest -q
```

Frontend validation:

```bash
cd frontend
npm run lint
npm run build
```

Live Ollama trace:

```bash
cd backend
python scripts/agent_trace.py --message "I need a room for 12 people tomorrow at 10 AM for two hours" --session-id release-check
```

## API summary

- `GET /api/health`
- `GET /api/rooms`
- `GET /api/rooms/{room_id}`
- `GET /api/resources`
- `POST /api/chat`
- `POST /api/bookings`
- `GET /api/bookings/{booking_reference}`
- `POST /api/bookings/{booking_reference}/demo-payment`

## Telegram bot

Telegram is implemented as a separate long-polling process and remains disabled until configured.

1. Open Telegram and start `@BotFather`.
2. Run `/newbot` and copy the generated bot token.
3. In `backend/.env`, set:

```text
TELEGRAM_BOT_TOKEN=<generated-token>
TELEGRAM_ENABLED=true
FRONTEND_BASE_URL=http://127.0.0.1:5173
```

Start Ollama and FastAPI first, then run Telegram polling from a separate terminal:

```bash
cd backend
source .venv/bin/activate
python -m app.telegram_bot
```

Available bot commands:

- `/start` begins or resets the booking conversation.
- `/help` displays booking instructions.
- `/cancel` clears the Telegram session and shared backend state.

Telegram and website conversations use separate namespaced sessions. Telegram uses the existing agent, database tools, deterministic ranking, booking hold service, and checkout page. Do not run two Telegram polling processes with the same bot token.

The bot uses namespaced Telegram sessions, the existing `/api/chat` endpoint, and `/api/bookings` shared booking service. Web and Telegram histories remain separate. Webhook delivery is the future production replacement for long polling and requires the bot token, public HTTPS URL, and Telegram webhook registration.

## Agent trace

Run a live Ollama trace through the existing API:

```bash
cd backend
source .venv/bin/activate
python scripts/agent_trace.py
```

Development chat responses include `agent_trace` showing model-selected tools, arguments, tool results, and final responses.

Run deterministic scenario evaluation without Ollama:

```bash
cd backend
python evaluation/runner.py
```

Run live Ollama scenario evaluation:

```bash
python evaluation/runner.py --live --api-base-url http://127.0.0.1:8000/api
```

The agent uses LangChain/Ollama for structured extraction, clarification, model-generated tool calls, and explanation. Python remains responsible for hard constraints and room ranking: capacity, mandatory facilities, availability, operating hours, budget, location, value, and preferred resources must be evaluated deterministically. This prevents the LLM from reordering rooms or claiming unavailable inventory based on generated text. The agent communicates the ranked result but cannot use Ollama output to bypass the booking rules.

Recent improvements:

- One primary recommendation is ranked and presented first, with up to two useful alternatives.
- Assistant prices are calculated from backend hourly rates and actual duration.
- Assistant Markdown is rendered safely in the React interface.
- Ambiguous times such as “around 11” remain unresolved until AM/PM is confirmed.
- Clarification turns do not expose room search tools or invent room details.
- Requirement changes invalidate stale recommendations and selections.
- Website and Telegram booking both require explicit approval before a pending hold is created.
- Telegram has deterministic primary/alternative summaries, validated contact collection, and a complete final confirmation step.

The workflow state machine is: collecting requirements, needs clarification, searching resources, evaluating candidates, proposal ready, awaiting approval, collecting contact details, booking hold created, checkout ready, completed, and cancelled.

The website supports conversational booking and independent catalogue booking. Both use the same availability, price, pending-hold, and checkout services. Telegram uses namespaced sessions and the same chat/booking APIs. Mock rooms, facilities, prices, and payment confirmations are demonstration data only; no real inventory or payment is connected.

## Known limitations

- Demo payment does not integrate or collect real payment.
- Conversation state is in memory and resets when the backend restarts.
- No authentication or user accounts are included.
- SQLite is the default local database. PostgreSQL remains optional and may be configured by changing `DATABASE_URL`.
