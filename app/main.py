"""
FastAPI application — Gender classification endpoint.

GET /api/classify?name=<name>
  • Calls Genderize API (https://api.genderize.io)
  • Processes & validates the response
  • Stores every request in the database
  • Returns a structured JSON response
"""

from contextlib import asynccontextmanager
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI, Query, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import init_db, get_db
from app.models import ClassificationRecord

# ---------------------------------------------------------------------------
# Lifespan — initialise DB + shared HTTP client
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    app.state.http_client = httpx.AsyncClient(timeout=10.0)
    yield
    await app.state.http_client.aclose()


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Gender Classify API",
    description="Stage 0 — Backend API Integration & Data Processing Assessment",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Global exception handlers
# ---------------------------------------------------------------------------

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Return 422 for validation errors (e.g. wrong type for name)."""
    return JSONResponse(
        status_code=422,
        content={"status": "error", "message": "Unprocessable Entity: name must be a valid string"},
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    """Catch-all for unhandled errors → 500."""
    return JSONResponse(
        status_code=500,
        content={"status": "error", "message": "Internal server error"},
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _utc_now_iso() -> str:
    """Return current UTC time in ISO 8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------

@app.get("/api/classify")
async def classify(
    request: Request,
    name: str = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    # ---- 1. Input validation ------------------------------------------------
    if name is None or (isinstance(name, str) and name.strip() == ""):
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Missing or empty 'name' query parameter"},
        )

    name = name.strip()

    # ---- 2. Call Genderize API -----------------------------------------------
    client: httpx.AsyncClient = request.app.state.http_client
    try:
        resp = await client.get("https://api.genderize.io", params={"name": name})
        resp.raise_for_status()
        data = resp.json()
    except httpx.HTTPStatusError:
        return JSONResponse(
            status_code=502,
            content={"status": "error", "message": "Bad response from Genderize API"},
        )
    except (httpx.RequestError, Exception):
        return JSONResponse(
            status_code=502,
            content={"status": "error", "message": "Failed to reach Genderize API"},
        )

    # ---- 3. Extract fields ---------------------------------------------------
    gender = data.get("gender")
    probability = data.get("probability")
    count = data.get("count", 0)

    # ---- 4. Edge case: no prediction -----------------------------------------
    if gender is None or count == 0:
        # Persist the failed lookup
        record = ClassificationRecord(
            name=name,
            status="error",
            error_message="No prediction available for the provided name",
            processed_at=datetime.now(timezone.utc),
        )
        db.add(record)
        await db.commit()

        return JSONResponse(
            status_code=200,
            content={
                "status": "error",
                "message": "No prediction available for the provided name",
            },
        )

    # ---- 5. Process ----------------------------------------------------------
    sample_size = count
    is_confident = probability >= 0.7 and sample_size >= 100
    processed_at = _utc_now_iso()

    # ---- 6. Persist to DB ----------------------------------------------------
    record = ClassificationRecord(
        name=name,
        gender=gender,
        probability=probability,
        sample_size=sample_size,
        is_confident=is_confident,
        processed_at=datetime.now(timezone.utc),
        status="success",
    )
    db.add(record)
    await db.commit()

    # ---- 7. Respond ----------------------------------------------------------
    return {
        "status": "success",
        "data": {
            "name": name,
            "gender": gender,
            "probability": probability,
            "sample_size": sample_size,
            "is_confident": is_confident,
            "processed_at": processed_at,
        },
    }
