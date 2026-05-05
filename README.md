# 🎓 College Analytics Dashboard - Project Overview

A production-grade, end-to-end data engineering and visualization system that transforms messy college data into a premium, interactive dashboard.

## 🚀 Key Features

*   **Modular Data Pipeline**: Robust cleaning scripts that handle duplicate columns, normalize text, validate emails, and standardize phone numbers.
*   **Premium UI/UX**: Modern dark-themed dashboard with glassmorphism, smooth animations, and responsive layouts.
*   **Interactive Analytics**: 8+ chart types including Treemaps, Heatmaps, Funnels, and Donut charts with real-time filtering.
*   **Robust Backend**: FastAPI-powered REST API for data access and dashboard integration.
*   **Database Optimized**: Production-ready schema with PostgreSQL support (and SQLite fallback).
*   **Dockerized Deployment**: Fully containerized with Docker and Nginx reverse proxy.

## 📁 Project Structure

```text
3rd onee/
├── app/
│   ├── api/             # FastAPI REST Endpoints
│   ├── cleaning/        # Data Cleaning Pipeline
│   ├── dashboard/       # Dash Application & Assets
│   ├── database/        # SQLAlchemy Models & Loaders
│   └── config.py        # Centralized Configuration
├── data/
│   ├── raw/             # Original Messy CSV
│   └── cleaned/         # Cleaned CSV & Audit Logs
├── nginx/               # Reverse Proxy Configuration
├── tests/               # Unit Tests
├── Dockerfile           # App Container Configuration
├── docker-compose.yml   # Multi-container Orchestration
├── main.py              # Application Entry Point
└── requirements.txt     # Python Dependencies
```

## 🛠️ Technology Stack

*   **Backend**: Python, Pandas, NumPy, FastAPI
*   **Visualization**: Dash, Plotly, CSS3 (Glassmorphism)
*   **Database**: PostgreSQL (via SQLAlchemy ORM)
*   **Deployment**: Docker, Nginx

## 🏁 How to Run Locally

### 1. Standard Run (Python)
1. Install dependencies: `pip install -r requirements.txt`
2. Run the main script: `python main.py`
3. Access:
    *   **Dashboard**: `http://localhost:8050`
    *   **API Docs**: `http://localhost:8000/docs`

### 2. Docker Deployment (Recommended)
1. Ensure Docker is running.
2. Build and start: `docker-compose up --build`
3. Access:
    *   **Dashboard (via Nginx)**: `http://localhost`
    *   **API Endpoints**: `http://localhost/api/colleges`

## 📊 Analytics Highlights

*   **Treemap**: Visualize college distribution by City and Institution Type.
*   **Funnel Chart**: Audit the data cleaning progress from raw rows to verified contacts.
*   **Contact Explorer**: Searchable interface to quickly find TPO, Director, and Principal details.
*   **Heatmap**: Identify data completeness gaps across the entire dataset.

---
> [!TIP]
> The system automatically runs the data cleaning pipeline and initializes the database on first run if cleaned data is missing.
