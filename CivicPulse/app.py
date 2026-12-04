"""Unified ASGI deployment entrypoint serving Streamlit UI at / and FastAPI at /api."""

from contextlib import asynccontextmanager
import os
from pathlib import Path
import sys

from starlette.routing import Mount
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.database import initialize_database
from backend.main import app as fastapi_app
from src.predict import load_models


@asynccontextmanager
async def lifespan(_app):
    """Ensure SQLite schema is migrated and ML models are warmed on startup."""
    initialize_database()
    load_models()
    yield


SCRIPT_PATH = str(BASE_DIR / "dashboard" / "app.py")

app = st.App(
    SCRIPT_PATH,
    routes=[Mount("/api", app=fastapi_app)],
    lifespan=lifespan,
)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8501"))
    app.run(
        config={
            "server.address": os.environ.get("HOST", "0.0.0.0"),
            "server.port": port,
            "server.headless": True,
        }
    )
