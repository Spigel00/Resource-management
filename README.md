# Corporate Resource Booking MVP

A local, chat-first corporate room booking platform built with React and TypeScript, FastAPI, SQLAlchemy, PostgreSQL, Ollama, and deterministic Python matching.

## Prerequisites

- Python 3.10 or newer
- Node.js 20 or newer
- PostgreSQL 14 or newer
- Ollama

## Repository structure

```text
backend/
  app/api/          REST routes
  app/agent/        Ollama extraction and controlled tools
  app/models/       SQLAlchemy models
  app/schemas/      Pydantic request and response models
  app/services/     Matching, availability, booking, and chat logic
  app/seed/         Eight-room mock catalogue
  tests/            Pytest API tests
frontend/
  src/              React chat, catalogue, and checkout UI
```

## PostgreSQL setup

Install PostgreSQL locally. The application does not use Docker or containers.

```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
sudo -u postgres createdb resource_booking
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'postgres';"
```

Copy the environment template and confirm the database URL:

```bash
cd backend
cp .env.example .env
```

The default PostgreSQL URL is:

```text
postgresql+psycopg://postgres:postgres@localhost:5432/resource_booking
```

If PostgreSQL has not yet been installed on the machine, the backend can use its SQLite development database:

```bash
cd backend
DATABASE_URL=sqlite:///./dev_resource_booking.db .venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

SQLite is for local development and tests only. PostgreSQL is the production database target.

## Backend setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

FastAPI creates the tables and seeds eight rooms automatically at startup. Alembic configuration and the initial migration are also included:

```bash
alembic upgrade head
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

Frontend production validation:

```bash
cd frontend
npm run build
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

## Known limitations

- Demo payment does not integrate or collect real payment.
- Conversation state is in memory and resets when the backend restarts.
- No authentication or user accounts are included.
- PostgreSQL locking and hold expiry require the PostgreSQL runtime for production-style concurrency validation.
