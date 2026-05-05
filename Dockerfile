# ─────────────────────────────────────────────────────────────
# College Analytics Dashboard - Dockerfile
# ─────────────────────────────────────────────────────────────

FROM python:3.10-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
ENV APP_HOME /app

# Create directory for the app
WORKDIR $APP_HOME

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Create data directories if they don't exist
RUN mkdir -p data/raw data/cleaned

# Expose ports for FastAPI (8000) and Dash (8050)
EXPOSE 8000 8050

# Run the application
CMD ["python", "main.py"]
