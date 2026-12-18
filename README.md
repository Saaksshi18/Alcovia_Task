# Alcovia AI Assistant – Backend Take-Home

A role-based FastAPI backend providing tools for an AI assistant designed for the Alcovia teen learning platform.

## Features

- **Authentication & authorization:** Supports teen, parent, and coach roles with student-level access control.
- **Student tools:** List students and retrieve individual learning roadmaps.
- **Session management:** List upcoming and past sessions, and reschedule eligible sessions.
- **Progress tracking:** Retrieve progress logs within a specified date range.
- **FAQ search:** Search FAQs using relevance-based ranking and role-based visibility.
- **Coach escalation:** Create coach follow-up tasks.
- **Feedback logging:** Record student feedback.
- **Persistence:** Store successful actions in an append-only JSONL log and restore state on application startup.
- **Reset:** Restore original data and clear persisted actions.
- **Tool discovery:** Expose tool descriptions and argument schemas through an API endpoint.

## Tech Stack

Python, FastAPI, Pydantic, JSON, Pytest

## Project Structure

```text
app/          Application source code
data/         JSON datasets
tests/        Automated test suite
actions_log.jsonl
requirements.txt
README.md
```

## Setup and Run

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the API:

```bash
uvicorn app.main:app --reload
```

API documentation is available at:

`http://127.0.0.1:8000/docs`

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Health check |
| GET | `/tools` | Discover available tools |
| POST | `/tools/{tool_name}` | Execute a tool |
| POST | `/reset` | Reset application state |

Tool requests use `caller_id`, `role`, and `args`. Responses follow a consistent success/error envelope.

## Testing

Run the complete test suite:

```bash
pytest -v
```

**Test result:** 67 tests passed.

## Design Considerations

The implementation enforces role-based access, validates tool arguments, handles inconsistent source data, uses application metadata as the authoritative clock, and persists mutations for recovery after application restarts.