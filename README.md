# Gender Classify API

**Stage 0 — Backend API Integration & Data Processing Assessment**

A FastAPI service that classifies names by gender using the [Genderize.io](https://api.genderize.io) API. Every request is logged to a local SQLite database for auditing and analytics.

---

## Features

- **GET `/api/classify?name=<name>`** — Classify a name by gender
- Calls the Genderize API and processes the response
- Computes `is_confident` based on probability ≥ 0.7 **and** sample_size ≥ 100
- Generates `processed_at` timestamp (UTC, ISO 8601) on every request
- Stores all requests in an SQLite database
- Full input validation (400 / 422) and error handling (500 / 502)
- CORS enabled for all origins

## Tech Stack

| Layer       | Technology         |
| ----------- | ------------------ |
| Framework   | FastAPI            |
| HTTP Client | httpx (async)      |
| Database    | SQLite + aiosqlite |
| ORM         | SQLAlchemy 2.0     |
| Server      | Uvicorn            |

## Setup

```bash
# 1. Create a virtual environment
python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`.

## API Usage

### Successful Classification

```
GET /api/classify?name=james
```

```json
{
  "status": "success",
  "data": {
    "name": "james",
    "gender": "male",
    "probability": 0.99,
    "sample_size": 1234,
    "is_confident": true,
    "processed_at": "2026-04-13T12:00:00Z"
  }
}
```

### Error Responses

| Scenario                    | Status | Message                                          |
| --------------------------- | ------ | ------------------------------------------------ |
| Missing / empty `name`      | 400    | Missing or empty 'name' query parameter          |
| Non-string `name`           | 422    | Unprocessable Entity: name must be a valid string |
| No gender prediction        | 200    | No prediction available for the provided name    |
| Genderize API unreachable   | 502    | Failed to reach Genderize API                    |
| Unexpected server error     | 500    | Internal server error                            |

## License

MIT
