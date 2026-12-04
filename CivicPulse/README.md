# CivicPulse — AI Public Grievance Classification & Triage System

CivicPulse is an end-to-end civic grievance classification, safety-hazard triage, location extraction, and human-in-the-loop review platform built with **scikit-learn**, **spaCy**, **FastAPI**, **SQLite**, and **Streamlit**.

## Key Features

- **Department & Urgency Classification (`src/predict.py`)**: Uses trained TF-IDF + Logistic Regression pipelines (`models/department_model.pkl` and `models/urgency_model.pkl`) to route complaints across 9 municipal departments (94.57% test accuracy) and predict urgency (`low`, `medium`, `high` — 75.00% test accuracy), returning top-3 candidate predictions and confidence scores.
- **Safety Hazard Escalation**: Detects critical safety indicators (live/sparking electric wires, gas leaks, building collapse, open manholes, etc.) and automatically escalates urgency to `critical` with explicit review flags.
- **Location Extraction (`src/location_extractor.py`)**: Combines spaCy NER (`en_core_web_sm`) with case-sensitive proper-noun and civic-zone regex patterns (`Sector`, `Ward`, `Block`, `Phase`, landmarks) while avoiding false positives on generic words.
- **FastAPI REST Backend (`backend/main.py` & `backend/database.py`)**: Provides `/predict`, `/complaints`, `/complaints/{id}`, `/complaints/{id}/review`, `/stats`, `/metadata`, and `/health` backed by SQLite (WAL mode + safe schema migrations).
- **Modern Multipage Streamlit Dashboard (`dashboard/app.py` & `streamlit_app.py`)**:
  - **Dashboard**: Real-time KPIs, interactive Apache ECharts visualizations, and recent tickets with a detail side drawer.
  - **Submit complaint**: Citizen intake form with quick-fill sample pills, persistent AI triage breakdown, top-3 confidence tables, and safety warnings.
  - **Priority queue**: Triage view ranked by safety hazard, urgency, and review status with one-click approval.
  - **All complaints**: Live search, department/urgency/status filters, confidence progress bars, and ticket inspection/deletion drawer.
  - **Human review**: Queue scoped to `Pending review` or `All complaints` with reviewer notes, confidence diagnostics, and status lifecycle updates (`Approved`, `In Progress`, `Resolved`).
  - **Reports & analytics**: Department workload, urgency mix, workflow pipeline charts, and CSV export.

## Project Structure

```text
CivicPulse/
├── app.py                     # Unified ASGI entrypoint (Streamlit at / + FastAPI at /api)
├── streamlit_app.py           # Streamlit Community Cloud entrypoint
├── Dockerfile                 # Container image for cloud or local Docker deployment
├── render.yaml                # Render deployment blueprint
├── requirements.txt           # Python runtime dependencies (includes en_core_web_sm wheel)
├── .streamlit/config.toml     # Dual light/dark Streamlit theme configuration
├── backend/
│   ├── database.py            # SQLite connection manager & schema migrations
│   └── main.py                # FastAPI REST API
├── dashboard/
│   ├── app.py                 # Multipage Streamlit entrypoint (st.navigation)
│   ├── app_pages/             # Modular dashboard pages
│   └── utils/
│       ├── api_client.py      # Cached API/service client & UI helpers
│       └── navigation.py      # Shared multipage navigation builder
├── database/
│   └── civicpulse.db          # SQLite persistence store
├── models/                    # Trained scikit-learn pipelines (.pkl)
├── src/
│   ├── location_extractor.py
│   ├── predict.py
│   └── ...                    # Dataset cleaning, EDA, and training scripts
└── tests/                     # Automated unit, API, and Streamlit AppTest suites
```

## Quick Start (Unified Server)

From the `CivicPulse/` directory:

```powershell
# Activate virtual environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Install dependencies (if setting up fresh)
pip install -r requirements.txt

# Run unified server (Streamlit UI at http://127.0.0.1:8501, API at http://127.0.0.1:8501/api)
streamlit run app.py --server.port 8501
# Or via uvicorn:
uvicorn app:app --host 0.0.0.0 --port 8501
```

### Running Separate Backend & Frontend (Optional)

```powershell
# Terminal 1: FastAPI backend
uvicorn backend.main:app --host 127.0.0.1 --port 8000

# Terminal 2: Streamlit frontend pointing to external API
$env:CIVICPULSE_API_URL = "http://127.0.0.1:8000"
streamlit run dashboard/app.py --server.port 8501
```

## Cloud & Container Deployment

- **Streamlit Community Cloud**: Deploy repository `Ayush-sharma7/Mini-project-`, branch `main`, main file path `CivicPulse/streamlit_app.py`.
- **Docker**:
  ```bash
  cd CivicPulse
  docker build -t civicpulse .
  docker run -p 8501:8501 civicpulse
  ```
- **Render**: Use `CivicPulse/render.yaml`.

## Running Tests

```powershell
cd CivicPulse
python -m unittest discover -s tests -v
```
