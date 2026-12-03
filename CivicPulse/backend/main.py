
import sys
import json

from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

base = Path(__file__).resolve().parent.parent
src_path = base / "src"

sys.path.insert(0, str(src_path))

from predict import predict_complaint
from backend.database import get_connection, initialize_database

initialize_database()

app = FastAPI(
    title="CivicPulse API",
    description="AI-powered public grievance classification and routing system",
    version="1.0.0"
)


class ComplaintRequest(BaseModel):
    complaint: str = Field(
        min_length=5,
        max_length=2000
    )
    
    
class ReviewRequest(BaseModel):
    department: str
    urgency: str
    status: str


def format_complaint(row):
    complaint = dict(row)

    complaint["location"] = json.loads(complaint["location"])
    complaint["matched_safety_phrases"] = json.loads(
        complaint["matched_safety_phrases"]
    )
    complaint["review_reasons"] = json.loads(
        complaint["review_reasons"]
    )

    complaint["possible_safety_hazard"] = bool(
        complaint["possible_safety_hazard"]
    )

    complaint["review_required"] = bool(
        complaint["review_required"]
    )

    return complaint


@app.get("/")
def home():
    return {
        "message": "Welcome to CivicPulse API",
        "status": "Running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "project": "CivicPulse",
        "database": "Connected"
    }


@app.post("/predict")
def predict(request: ComplaintRequest):
    try:
        result = predict_complaint(request.complaint)

        connection = get_connection()

        cursor = connection.execute(
            """
            INSERT INTO complaints (
                complaint,
                department,
                urgency,
                department_confidence,
                urgency_confidence,
                location,
                location_type,
                possible_safety_hazard,
                matched_safety_phrases,
                review_required,
                review_reasons,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result["complaint"],
                result["department"],
                result["urgency"],
                result["department_confidence"],
                result["urgency_confidence"],
                json.dumps(result["location"]),
                result["location_type"],
                int(result["possible_safety_hazard"]),
                json.dumps(result["matched_safety_phrases"]),
                int(result["review_required"]),
                json.dumps(result["review_reasons"]),
                result["status"]
            )
        )

        connection.commit()
        complaint_id = cursor.lastrowid
        connection.close()

        result["complaint_id"] = complaint_id

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Prediction or database operation failed."
        )


@app.get("/complaints")
def get_complaints():
    connection = get_connection()

    rows = connection.execute(
        "SELECT * FROM complaints ORDER BY created_at DESC"
    ).fetchall()

    connection.close()

    return {
    "total": len(rows),
    "complaints": [format_complaint(row) for row in rows]
    }


@app.get("/complaints/{complaint_id}")
def get_complaint(complaint_id: int):
    connection = get_connection()

    row = connection.execute(
        "SELECT * FROM complaints WHERE id = ?",
        (complaint_id,)
    ).fetchone()

    connection.close()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Complaint not found."
        )

    return format_complaint(row)



@app.put("/complaints/{complaint_id}/review")
def review_complaint(complaint_id: int, request: ReviewRequest):
    departments = {
        "Electricity Department",
        "Water Supply Department",
        "Sanitation Department",
        "Roads Department",
        "Drainage Department",
        "Revenue Department",
        "Public Health Department",
        "Transport Department",
        "Welfare Department"
    }

    valid_urgencies = {"low", "medium", "high", "critical"}
    valid_statuses = {"Approved", "In Progress", "Resolved"}

    if request.department not in departments:
        raise HTTPException(
            status_code=400,
            detail="Invalid department."
        )

    if request.urgency.lower() not in valid_urgencies:
        raise HTTPException(
            status_code=400,
            detail="Invalid urgency level."
        )

    if request.status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid complaint status."
        )

    connection = get_connection()

    cursor = connection.execute(
        """
        UPDATE complaints
        SET department = ?,
            urgency = ?,
            status = ?,
            review_required = 0
        WHERE id = ?
        """,
        (
            request.department,
            request.urgency.lower(),
            request.status,
            complaint_id
        )
    )

    connection.commit()
    connection.close()

    if cursor.rowcount == 0:
        raise HTTPException(
            status_code=404,
            detail="Complaint not found."
        )

    return {
        "message": "Complaint reviewed successfully.",
        "complaint_id": complaint_id,
        "department": request.department,
        "urgency": request.urgency.lower(),
        "status": request.status,
        "review_required": False
    }
