"""
Main Application Entry Point
─────────────────────────────────────────────────────────────
Runs the complete College Analytics system:
1. Data cleaning pipeline
2. Database loading
3. FastAPI + Dash servers
"""

import logging
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from threading import Thread

from app.config import API_HOST, API_PORT, API_DEBUG, DASH_PORT, CLEANED_CSV_PATH
from app.cleaning.pipeline import run_pipeline
from app.database.loader import load_data_to_db
from app.database.models import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def initialize_data():
    """Run cleaning pipeline and load data into database."""
    # Step 1: Clean data (skip if already cleaned)
    if not CLEANED_CSV_PATH.exists():
        logger.info("🧹 Running data cleaning pipeline...")
        run_pipeline()
    else:
        logger.info("✅ Cleaned data already exists, skipping cleaning pipeline")

    # Step 2: Initialize DB and load data
    logger.info("🗄️  Loading data into database...")
    init_db()
    count = load_data_to_db()
    logger.info(f"✅ Loaded {count} records into database")


def run_dashboard():
    """Run Dash dashboard in a separate thread."""
    from app.dashboard.app import create_dash_app
    dash_app = create_dash_app()
    dash_app.run(host="0.0.0.0", port=DASH_PORT, debug=False)


def main():
    """Main entry point."""
    logger.info("=" * 60)
    logger.info("🎓 College Analytics Dashboard - Starting Up")
    logger.info("=" * 60)

    # Initialize data
    initialize_data()

    # Start dashboard in background thread
    logger.info(f"📊 Starting Dashboard on port {DASH_PORT}...")
    dash_thread = Thread(target=run_dashboard, daemon=True)
    dash_thread.start()

    # Start FastAPI
    logger.info(f"🚀 Starting API on port {API_PORT}...")
    from app.api.main import app
    uvicorn.run(app, host=API_HOST, port=API_PORT, log_level="info")


if __name__ == "__main__":
    main()
