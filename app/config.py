"""
Application Configuration
Centralized configuration using environment variables with sensible defaults.
"""

import os
from pathlib import Path

# ─────────────────────────────────────────────────────────────
# Path Configuration
# ─────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
CLEANED_DATA_DIR = DATA_DIR / "cleaned"

RAW_CSV_PATH = RAW_DATA_DIR / "colleges_raw.csv"
CLEANED_CSV_PATH = CLEANED_DATA_DIR / "colleges_cleaned.csv"
CLEANING_LOG_PATH = CLEANED_DATA_DIR / "cleaning_log.json"

# ─────────────────────────────────────────────────────────────
# Database Configuration
# ─────────────────────────────────────────────────────────────
# Supports both PostgreSQL and SQLite
# Set DATABASE_URL env var for PostgreSQL:
#   postgresql://user:password@localhost:5432/college_analytics
# Falls back to SQLite for local development
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{BASE_DIR / 'data' / 'college_analytics.db'}"
)

# PostgreSQL-specific settings (used when DATABASE_URL starts with postgresql)
DB_POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "10"))
DB_MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "20"))
DB_POOL_TIMEOUT = int(os.getenv("DB_POOL_TIMEOUT", "30"))

# ─────────────────────────────────────────────────────────────
# API Configuration
# ─────────────────────────────────────────────────────────────
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
API_DEBUG = os.getenv("API_DEBUG", "true").lower() == "true"
API_TITLE = "College Analytics API"
API_VERSION = "1.0.0"
API_DESCRIPTION = "Production-grade REST API for College Analytics Dashboard"

# ─────────────────────────────────────────────────────────────
# Dashboard Configuration
# ─────────────────────────────────────────────────────────────
DASH_HOST = os.getenv("DASH_HOST", "0.0.0.0")
DASH_PORT = int(os.getenv("DASH_PORT", "8050"))
DASH_DEBUG = os.getenv("DASH_DEBUG", "true").lower() == "true"

# ─────────────────────────────────────────────────────────────
# Data Cleaning Configuration
# ─────────────────────────────────────────────────────────────
EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
PHONE_MIN_DIGITS = 10
PHONE_MAX_DIGITS = 12

# College type normalization mapping
COLLEGE_TYPE_MAP = {
    "private": "Private",
    "government": "Government",
    "govt": "Government",
    "public": "Government",
    "central govt": "Government",
    "state govt": "Government",
    "state government": "Government",
    "govt-aided": "Government Aided",
    "government (aided)": "Government Aided",
    "private (aided)": "Private Aided",
    "private aided": "Private Aided",
    "private, co-educational": "Private",
    "private, non-government": "Private",
    "private (women)": "Private",
    "private / unaided": "Private",
    "private university": "Private University",
    "private mba": "Private",
    "private (nursing)": "Private",
    "government/constituent": "Government",
    "government / constituent": "Government",
    "government university": "Government University",
    "state university": "Government University",
    "state government technical university": "Government University",
    "university (igkv)": "Government University",
    "autonomous /government state university": "Government University",
    "public / government (state-funded)": "Government",
    "private, christian minority institute": "Private",
    "engineering": "Engineering",
    "medical": "Medical",
    "allopathic": "Medical",
    "allopathic (nursing)": "Nursing",
    "ayurvedic": "Medical",
    "nursing": "Nursing",
    "nursing (gnm)": "Nursing",
    "paramedical": "Medical",
    "degree (bed)": "Education",
    "special education": "Education",
    "technical": "Technical",
    "general (eng med)": "General",
    "women's general": "General",
}

# ─────────────────────────────────────────────────────────────
# Color Theme (Premium Light Theme)
# ─────────────────────────────────────────────────────────────
COLORS = {
    "background": "#f8fafc",           # Slate 50
    "card_bg": "rgba(255, 255, 255, 0.8)",
    "card_border": "rgba(99, 102, 241, 0.1)",
    "text_primary": "#0f172a",         # Slate 900
    "text_secondary": "#475569",       # Slate 600
    "text_muted": "#94a3b8",           # Slate 400
    "accent_primary": "#4f46e5",       # Indigo 600
    "accent_secondary": "#7c3aed",     # Purple 600
    "accent_tertiary": "#0891b2",      # Cyan 600
    "accent_success": "#059669",       # Emerald 600
    "accent_warning": "#d97706",       # Amber 600
    "accent_danger": "#dc2626",        # Red 600
    "gradient_start": "#4f46e5",
    "gradient_end": "#7c3aed",
    "chart_colors": [
        "#4f46e5", "#7c3aed", "#0891b2", "#059669",
        "#d97706", "#dc2626", "#db2777", "#0d9488",
        "#ea580c", "#2563eb", "#9333ea", "#06b6d4",
    ],
}

