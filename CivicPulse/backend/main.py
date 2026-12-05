"""FastAPI backend service for CivicPulse grievance classification and management."""

from contextlib import asynccontextmanager
import json
import logging
from pathlib import Path
import sys
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.database import db_session, initialize_database
from src.predict import (
    SUPPORTED_STATUSES,
    SUPPORTED_URGENCIES,
    get_supported_departments,
    load_models,
    predict_complaint,
)

logger = logging.getLogger("civicpulse.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema and warm ML models on API startup."""
    initialize_database()
    load_models()
    yield


app = FastAPI(
    title="CivicPulse API",
    description="AI-powered public grievance classification, safety triage, and routing system",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ComplaintRequest(BaseModel):
    complaint: str = Field(min_length=5, max_length=2000)
    # Optional browser-provided GPS coordinates (only sent with citizen permission).
    gps_latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    gps_longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    gps_accuracy_m: float | None = Field(default=None, gt=0.0, le=100000.0)


class ReviewRequest(BaseModel):
    department: str
    urgency: str
    status: str
    reviewer_notes: str | None = Field(default=None, max_length=1000)
    review_required: bool = False


def _safe_json_loads(raw_value: Any, default: Any) -> Any:
    """Safely parse JSON text stored in SQLite, returning a default on malformed data."""
    if raw_value is None:
        return default
    if not isinstance(raw_value, str):
        return raw_value
    try:
        return json.loads(raw_value)
    except (json.JSONDecodeError, TypeError):
        return raw_value if raw_value else default


def format_complaint(row) -> dict[str, Any]:
    """Convert a SQLite complaint row into a JSON-serializable API dictionary."""
    complaint = dict(row)

    complaint["location"] = _safe_json_loads(complaint.get("location"), "Unknown")
    complaint["matched_safety_phrases"] = _safe_json_loads(
        complaint.get("matched_safety_phrases"), []
    )
    complaint["review_reasons"] = _safe_json_loads(
        complaint.get("review_reasons"), []
    )
    complaint["department_alternatives"] = _safe_json_loads(
        complaint.get("department_alternatives"), []
    )
    complaint["urgency_alternatives"] = _safe_json_loads(
        complaint.get("urgency_alternatives"), []
    )
    complaint["possible_safety_hazard"] = bool(
        complaint.get("possible_safety_hazard")
    )
    complaint["review_required"] = bool(complaint.get("review_required"))

    latitude = complaint.get("gps_latitude")
    longitude = complaint.get("gps_longitude")
    complaint["gps_maps_url"] = (
        f"https://www.google.com/maps?q={latitude},{longitude}"
        if latitude is not None and longitude is not None
        else None
    )

    return complaint


@app.get("/")
def home():
    return {
        "message": "Welcome to CivicPulse API",
        "status": "Running",
        "version": app.version,
    }


@app.get("/health")
def health():
    try:
        with db_session() as connection:
            connection.execute("SELECT 1").fetchone()
        load_models()
    except Exception as error:
        logger.exception("Health check failed")
        raise HTTPException(
            status_code=503,
            detail=f"Service unhealthy: {error}",
        ) from error

    return {
        "status": "healthy",
        "project": "CivicPulse",
        "version": app.version,
        "database": "Connected",
        "models": "Loaded",
    }


@app.get("/metadata")
def get_metadata():
    return {
        "departments": get_supported_departments(),
        "urgencies": list(SUPPORTED_URGENCIES),
        "statuses": list(SUPPORTED_STATUSES),
    }


@app.post("/predict")
def predict(request: ComplaintRequest):
    # Latitude and longitude must be provided together.
    if (request.gps_latitude is None) != (request.gps_longitude is None):
        raise HTTPException(
            status_code=400,
            detail="GPS latitude and longitude must be provided together.",
        )

    if request.gps_accuracy_m is not None and request.gps_latitude is None:
        raise HTTPException(
            status_code=400,
            detail="GPS accuracy can only be provided with GPS coordinates.",
        )

    try:
        result = predict_complaint(request.complaint)

        # Keep GPS coordinates separate from the NLP-extracted text location.
        result["gps_latitude"] = request.gps_latitude
        result["gps_longitude"] = request.gps_longitude
        result["gps_accuracy_m"] = request.gps_accuracy_m
        result["gps_maps_url"] = (
            f"https://www.google.com/maps?q={request.gps_latitude},{request.gps_longitude}"
            if request.gps_latitude is not None
            and request.gps_longitude is not None
            else None
        )

        with db_session() as connection:
            cursor = connection.execute(
                """
                INSERT INTO complaints (
                    complaint,
                    department,
                    urgency,
                    department_confidence,
                    urgency_confidence,
                    department_alternatives,
                    urgency_alternatives,
                    location,
                    location_type,
                    gps_latitude,
                    gps_longitude,
                    gps_accuracy_m,
                    possible_safety_hazard,
                    matched_safety_phrases,
                    review_required,
                    review_reasons,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result["complaint"],
                    result["department"],
                    result["urgency"],
                    result["department_confidence"],
                    result["urgency_confidence"],
                    json.dumps(result["department_alternatives"]),
                    json.dumps(result["urgency_alternatives"]),
                    json.dumps(result["location"]),
                    result["location_type"],
                    result["gps_latitude"],
                    result["gps_longitude"],
                    result["gps_accuracy_m"],
                    int(result["possible_safety_hazard"]),
                    json.dumps(result["matched_safety_phrases"]),
                    int(result["review_required"]),
                    json.dumps(result["review_reasons"]),
                    result["status"],
                ),
            )
            connection.commit()
            complaint_id = cursor.lastrowid

        result["complaint_id"] = complaint_id
        return result

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    except Exception as error:
        logger.exception("Prediction or database operation failed")
        raise HTTPException(
            status_code=500,
            detail="Prediction or database operation failed.",
        ) from error



@app.get("/complaints")
def get_complaints(
    department: str | None = None,
    urgency: str | None = None,
    status: str | None = None,
    review_required: bool | None = None,
    safety_hazard: bool | None = None,
    search: str | None = None,
    limit: Annotated[int | None, Query(ge=1, le=1000)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    clauses: list[str] = []
    params: list[Any] = []

    if department:
        clauses.append("department = ?")
        params.append(department)
    if urgency:
        clauses.append("urgency = ?")
        params.append(urgency.lower())
    if status:
        clauses.append("status = ?")
        params.append(status)
    if review_required is not None:
        clauses.append("review_required = ?")
        params.append(int(review_required))
    if safety_hazard is not None:
        clauses.append("possible_safety_hazard = ?")
        params.append(int(safety_hazard))
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        clauses.append(
            "(CAST(id AS TEXT) LIKE ? OR complaint LIKE ? OR department LIKE ? OR location LIKE ?)"
        )
        params.extend([pattern, pattern, pattern, pattern])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    base_sql = f"SELECT * FROM complaints {where_sql} ORDER BY created_at DESC, id DESC"

    if limit is not None:
        query_sql = f"{base_sql} LIMIT ? OFFSET ?"
        query_params = [*params, limit, offset]
    else:
        query_sql = base_sql
        query_params = params

    with db_session() as connection:
        total_row = connection.execute(
            f"SELECT COUNT(*) AS cnt FROM complaints {where_sql}",
            params,
        ).fetchone()
        rows = connection.execute(query_sql, query_params).fetchall()

    return {
        "total": int(total_row["cnt"]) if total_row else len(rows),
        "complaints": [format_complaint(row) for row in rows],
    }


@app.get("/complaints/{complaint_id}")
def get_complaint(complaint_id: int):
    with db_session() as connection:
        row = connection.execute(
            "SELECT * FROM complaints WHERE id = ?",
            (complaint_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    return format_complaint(row)


@app.put("/complaints/{complaint_id}/review")
def review_complaint(complaint_id: int, request: ReviewRequest):
    valid_departments = set(get_supported_departments())
    valid_urgencies = set(SUPPORTED_URGENCIES)
    valid_statuses = set(SUPPORTED_STATUSES)

    normalized_urgency = request.urgency.strip().lower()
    cleaned_notes = request.reviewer_notes.strip() if request.reviewer_notes else None

    if request.department not in valid_departments:
        raise HTTPException(status_code=400, detail="Invalid department.")
    if normalized_urgency not in valid_urgencies:
        raise HTTPException(status_code=400, detail="Invalid urgency level.")
    if request.status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Invalid complaint status.")

    with db_session() as connection:
        cursor = connection.execute(
            """
            UPDATE complaints
            SET department = ?,
                urgency = ?,
                status = ?,
                reviewer_notes = COALESCE(?, reviewer_notes),
                review_required = ?,
                reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                request.department,
                normalized_urgency,
                request.status,
                cleaned_notes,
                int(request.review_required),
                complaint_id,
            ),
        )
        connection.commit()

        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Complaint not found.")

        updated = connection.execute(
            "SELECT * FROM complaints WHERE id = ?",
            (complaint_id,),
        ).fetchone()

    return {
        "message": "Complaint reviewed successfully.",
        "complaint_id": complaint_id,
        "department": request.department,
        "urgency": normalized_urgency,
        "status": request.status,
        "reviewer_notes": updated["reviewer_notes"] if updated else cleaned_notes,
        "review_required": bool(request.review_required),
    }


@app.delete("/complaints/{complaint_id}")
def delete_complaint(complaint_id: int):
    with db_session() as connection:
        cursor = connection.execute(
            "DELETE FROM complaints WHERE id = ?",
            (complaint_id,),
        )
        connection.commit()

    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    return {"message": "Complaint deleted successfully.", "complaint_id": complaint_id}


@app.get("/stats")
def get_stats():
    with db_session() as connection:
        rows = connection.execute("SELECT * FROM complaints").fetchall()

    complaints = [format_complaint(row) for row in rows]
    total = len(complaints)
    pending_reviews = sum(1 for c in complaints if c["review_required"])
    high_priority = sum(1 for c in complaints if c["urgency"] in {"high", "critical"})
    safety_hazards = sum(1 for c in complaints if c["possible_safety_hazard"])
    resolved = sum(1 for c in complaints if c["status"] == "Resolved")

    by_department: dict[str, int] = {}
    by_urgency: dict[str, int] = {}
    by_status: dict[str, int] = {}
    for item in complaints:
        by_department[item["department"]] = by_department.get(item["department"], 0) + 1
        by_urgency[item["urgency"]] = by_urgency.get(item["urgency"], 0) + 1
        by_status[item["status"]] = by_status.get(item["status"], 0) + 1

    return {
        "total": total,
        "pending_reviews": pending_reviews,
        "high_priority": high_priority,
        "safety_hazards": safety_hazards,
        "resolved": resolved,
        "by_department": by_department,
        "by_urgency": by_urgency,
        "by_status": by_status,
    }
