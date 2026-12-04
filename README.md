# CivicPulse — AI Public Grievance Classification & Triage System

[![Python 3.13](https://img.shields.io/badge/Python-3.13-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.68%2B-FF4B4B.svg)](https://streamlit.io/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.9.1-F7931E.svg)](https://scikit-learn.org/)

**CivicPulse** is an end-to-end AI-assisted public grievance intake, classification, safety-hazard triage, location extraction, and human-in-the-loop review platform. All project code lives inside [`CivicPulse/`](./CivicPulse).

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [ML Models & Performance](#ml-models--performance)
- [Installation & Quick Start](#installation--quick-start)
- [Configuration (Environment Variables)](#configuration-environment-variables)
- [API Reference](#api-reference)
- [Deployment](#deployment)
- [Running Automated Tests](#running-automated-tests)

---

## Overview

Municipal grievance portals often receive unstructured citizen complaints without department tags, urgency priorities, or structured location metadata. CivicPulse automates first-pass triage while preserving **human-in-the-loop verification**:

1. Citizens submit free-text complaints.
2. **NLP pipelines** predict the responsible department (across 9 municipal departments) and urgency level (`low`, `medium`, `high`) with top-3 candidate scores.
3. A **safety-hazard detector** scans for life-safety indicators (such as live/sparking electric wires, gas leaks, building collapse, or open manholes) and automatically escalates urgency to `critical`.
4. A **hybrid NER + regex location extractor** identifies street names, landmarks, and numbered civic zones (`Sector 14`, `Ward 7`, `Block B`, `Phase 2`) without false positives on generic words.
5. **Administrators** review, verify, add reviewer notes, and track tickets from `Pending human review` through `Approved`, `In Progress`, and `Resolved`.

---

## Key Features

- **Multipage Streamlit Dashboard** (`st.navigation` + `st.Page`, dual light/dark theme via `.streamlit/config.toml`):
  - **Dashboard**: Real-time KPI cards, interactive Apache ECharts (`st.echarts_chart`) department and urgency visualizations, and recent tickets with a slide-over detail drawer.
  - **Submit complaint**: Citizen intake form with quick-fill sample pills, persistent AI triage breakdown, safety alerts, extracted location display, and top-3 department/urgency confidence tables.
  - **Priority queue**: Ranked triage view (Safety Hazard → Urgency → Review Flag) with category filters and one-click approval.
  - **All complaints**: Live search, department/urgency/status filters, AI confidence progress bars, and ticket inspection/deletion drawer.
  - **Human review**: Queue scoped to either `Pending review` or `All complaints` for editing department, urgency, workflow status, reviewer notes, and follow-up flags.
  - **Reports & analytics**: Department workload, urgency distribution, workflow pipeline charts, average confidence KPIs, and CSV report export.
- **FastAPI REST API** (`CivicPulse/backend/main.py`): Typed Pydantic validation, SQLite persistence in WAL mode with safe idempotent schema migrations, server-side filtering, statistics aggregation, and health checks.
- **Unified ASGI Server** (`CivicPulse/app.py`): Uses Streamlit's `st.App` to serve the Streamlit UI at `/` and mount FastAPI under `/api` on a single port.

---

## Architecture

```text
┌─────────────────────────── Unified Process (app.py / port 8501) ───────────────────────────┐
│                                                                                            │
│  Browser / Client ──▶ Streamlit UI (/) ──▶ utils/api_client.py ──▶ backend/main.py        │
│  REST Clients     ──▶ FastAPI (/api/*) ──────────────────────────▶   ├─ src/predict.py     │
│                                                                      ├─ location_extractor │
│                                                                      └─ backend/database   │
│                                                                           (SQLite WAL)     │
└────────────────────────────────────────────────────────────────────────────────────────────┘
```

- When `CIVICPULSE_API_URL` is unset (unified server or Streamlit Community Cloud), the dashboard communicates with the backend service layer in-process with `@st.cache_data` caching.
- When `CIVICPULSE_API_URL` is set (e.g. `http://127.0.0.1:8000`), the dashboard communicates over HTTP with the standalone FastAPI server.

---

## Project Structure

```text
Mini-project-/
├── .gitignore
├── README.md                          # Repository overview (this file)
└── CivicPulse/
    ├── app.py                         # Unified ASGI entrypoint (Streamlit at / + FastAPI at /api)
    ├── streamlit_app.py               # Streamlit Community Cloud entrypoint
    ├── Dockerfile                     # Production container image
    ├── .dockerignore
    ├── render.yaml                    # Render deployment blueprint
    ├── requirements.txt               # Runtime dependencies (includes en_core_web_sm wheel)
    ├── README.md                      # Detailed project guide
    ├── .streamlit/
    │   └── config.toml                # Dual light/dark theme & server config
    ├── backend/
    │   ├── __init__.py
    │   ├── database.py                # SQLite connection helper & schema migrations
    │   └── main.py                    # FastAPI REST endpoints
    ├── dashboard/
    │   ├── app.py                     # Multipage Streamlit entrypoint
    │   ├── app_pages/
    │   │   ├── dashboard.py
    │   │   ├── submit_complaint.py
    │   │   ├── priority_queue.py
    │   │   ├── all_complaints.py
    │   │   ├── human_review.py
    │   │   └── reports.py
    │   └── utils/
    │       ├── api_client.py          # Cached API/service client & UI helpers
    │       └── navigation.py          # Shared st.navigation configuration
    ├── database/
    │   └── civicpulse.db              # SQLite database
    ├── dataset/
    │   ├── raw/                       # Raw Chicago 311 & CivicDex datasets
    │   └── processed/                 # Cleaned splits, EDA charts & evaluation reports
    ├── models/
    │   ├── department_model.pkl       # Trained department classifier
    │   ├── urgency_model.pkl          # Active urgency classifier
    │   └── urgency_model_best.pkl     # Word + character n-gram urgency model
    ├── src/
    │   ├── __init__.py
    │   ├── location_extractor.py      # spaCy NER + regex civic location extractor
    │   ├── predict.py                 # Inference, top-k scoring & safety hazard escalation
    │   └── ...                        # Data download, cleaning, EDA & training scripts
    └── tests/
        ├── __init__.py
        ├── test_nlp.py                # Unit tests for location extraction & prediction
        ├── test_api.py                # FastAPI & unified ASGI integration tests
        └── test_dashboard.py          # Headless Streamlit AppTest suite
```

---

## ML Models & Performance

Trained on cleaned, deduplicated, leak-free splits (`CivicPulse/dataset/processed/`):

| Task | Model Pipeline | Test Accuracy | Test Macro F1 | Artifact |
| --- | --- | --- | --- | --- |
| **Department (9 classes)** | Word TF-IDF `(1,2)` + Balanced Logistic Regression | **94.57%** | **92.02%** | `models/department_model.pkl` |
| **Urgency (3 classes)** | Word TF-IDF `(1,2)` + Balanced Logistic Regression | **75.00%** | **74.90%** | `models/urgency_model.pkl` |
| **Urgency (Word+Char)** | Word + Char-WB TF-IDF + Balanced Logistic Regression | 73.91% | 74.20% | `models/urgency_model_best.pkl` |

**Supported Departments (9):**
`Drainage Department`, `Electricity Department`, `Public Health Department`, `Revenue Department`, `Roads Department`, `Sanitation Department`, `Transport Department`, `Water Supply Department`, `Welfare Department`.

---

## Installation & Quick Start

### 1. Prerequisites
- Python **3.11+** (tested on Python **3.13**)
- `pip`

### 2. Setup Environment

```powershell
cd CivicPulse

# Create and activate virtual environment (Windows PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies (automatically installs spaCy en_core_web_sm 3.8.0)
pip install -r requirements.txt
```

### 3. Run the Unified Application (Recommended)

```powershell
# Serves Streamlit UI at http://127.0.0.1:8501 and FastAPI at http://127.0.0.1:8501/api
streamlit run app.py --server.port 8501
```

Or via Uvicorn directly:

```powershell
uvicorn app:app --host 0.0.0.0 --port 8501
```

### 4. Run Separate Backend & Frontend (Optional)

```powershell
# Terminal 1: FastAPI backend
uvicorn backend.main:app --host 127.0.0.1 --port 8000

# Terminal 2: Streamlit frontend
$env:CIVICPULSE_API_URL = "http://127.0.0.1:8000"
streamlit run dashboard/app.py --server.port 8501
```

---

## Configuration (Environment Variables)

| Variable | Default | Description |
| --- | --- | --- |
| `CIVICPULSE_DB_PATH` | `CivicPulse/database/civicpulse.db` | Custom path to SQLite database file (useful for testing or persistent volumes). |
| `CIVICPULSE_API_URL` | *(unset — in-process mode)* | External FastAPI base URL (e.g. `http://127.0.0.1:8000`). |
| `PORT` | `8501` | Server port when running `python app.py` or Docker container. |
| `HOST` | `0.0.0.0` | Server bind address when running `python app.py`. |

---

## API Reference

When using the unified server (`app.py`), all endpoints below are mounted under **`/api`** (interactive docs at `/api/docs`). When running `backend.main:app` standalone, they sit at the root (`/`).

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/` | API status and version (`2.0.0`) |
| `GET` | `/health` | Verifies SQLite connectivity and loaded ML models |
| `GET` | `/metadata` | Returns valid departments, urgencies, and workflow statuses |
| `POST` | `/predict` | Classifies complaint (`5–2000` chars), extracts locations, checks safety hazards, and persists ticket |
| `GET` | `/complaints` | Lists complaints with optional `department`, `urgency`, `status`, `review_required`, `safety_hazard`, `search`, `limit`, `offset` params |
| `GET` | `/complaints/{complaint_id}` | Fetches a single complaint by ID |
| `PUT` | `/complaints/{complaint_id}/review` | Updates department, urgency, status, `reviewer_notes`, and `review_required` |
| `DELETE` | `/complaints/{complaint_id}` | Deletes a complaint by ID |
| `GET` | `/stats` | Returns aggregate ticket counts and distributions |

**Example `POST /api/predict` request:**

```bash
curl -X POST http://127.0.0.1:8501/api/predict \
  -H "Content-Type: application/json" \
  -d '{"complaint": "Live electric wire sparking near Sector 14 market."}'
```

---

## Deployment

### Streamlit Community Cloud
1. Go to [share.streamlit.io/deploy](https://share.streamlit.io/deploy).
2. Select repository **`Ayush-sharma7/Mini-project-`**, branch **`main`**, and main file path **`CivicPulse/streamlit_app.py`**.
3. Click **Deploy!**.

### Docker
```bash
cd CivicPulse
docker build -t civicpulse .
docker run -p 8501:8501 civicpulse
```

### Render
Use the included Blueprint in [`CivicPulse/render.yaml`](./CivicPulse/render.yaml) (configured for Docker runtime with `/api/health` health checks).

---

## Running Automated Tests

All unit tests, FastAPI/ASGI integration tests, and headless Streamlit `AppTest` UI tests use isolated temporary SQLite databases and do not modify `database/civicpulse.db`:

```powershell
cd CivicPulse
python -m unittest discover -s tests -v
```
