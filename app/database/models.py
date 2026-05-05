"""
Database Models & ORM Layer
─────────────────────────────────────────────────────────────
SQLAlchemy models for the College Analytics database.
Supports both PostgreSQL (production) and SQLite (development).
"""

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    create_engine,
    event,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

from app.config import DATABASE_URL, DB_POOL_SIZE, DB_MAX_OVERFLOW, DB_POOL_TIMEOUT

# ─────────────────────────────────────────────────────────────
# Engine & Session Setup
# ─────────────────────────────────────────────────────────────
engine_kwargs = {}

if DATABASE_URL.startswith("postgresql"):
    engine_kwargs = {
        "pool_size": DB_POOL_SIZE,
        "max_overflow": DB_MAX_OVERFLOW,
        "pool_timeout": DB_POOL_TIMEOUT,
        "pool_pre_ping": True,
    }

engine = create_engine(DATABASE_URL, echo=False, **engine_kwargs)

# Enable WAL mode for SQLite (better concurrent read performance)
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ─────────────────────────────────────────────────────────────
# College Model
# ─────────────────────────────────────────────────────────────
class College(Base):
    """SQLAlchemy model for the colleges table."""

    __tablename__ = "colleges"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    college_name = Column(String(500), nullable=False, index=True)
    college_type = Column(String(100), nullable=True, index=True)
    city = Column(String(100), nullable=True, index=True)
    state = Column(String(100), nullable=True)
    location = Column(Text, nullable=True)

    # TPO Details
    tpo_name = Column(String(200), nullable=True)
    tpo_email = Column(String(200), nullable=True)
    tpo_phone = Column(String(15), nullable=True)

    # Director Details
    director_name = Column(String(200), nullable=True)
    director_email = Column(String(200), nullable=True)
    director_phone = Column(String(15), nullable=True)

    # Principal Details
    principal_name = Column(String(200), nullable=True)
    principal_email = Column(String(200), nullable=True)
    principal_phone = Column(String(15), nullable=True)

    # Metadata
    data_completeness = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        """Convert model instance to dictionary."""
        return {
            "id": self.id,
            "college_name": self.college_name,
            "college_type": self.college_type,
            "city": self.city,
            "state": self.state,
            "location": self.location,
            "tpo_name": self.tpo_name,
            "tpo_email": self.tpo_email,
            "tpo_phone": self.tpo_phone,
            "director_name": self.director_name,
            "director_email": self.director_email,
            "director_phone": self.director_phone,
            "principal_name": self.principal_name,
            "principal_email": self.principal_email,
            "principal_phone": self.principal_phone,
            "data_completeness": self.data_completeness,
        }

    def __repr__(self):
        return f"<College(id={self.id}, name='{self.college_name}', city='{self.city}')>"


# ─────────────────────────────────────────────────────────────
# Database Initialization
# ─────────────────────────────────────────────────────────────
def init_db():
    """Create all tables if they don't exist."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency: yield a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ─────────────────────────────────────────────────────────────
# PostgreSQL Schema (for manual migration)
# ─────────────────────────────────────────────────────────────
POSTGRES_SCHEMA = """
-- College Analytics Database Schema
-- Run this in PostgreSQL for production deployment

CREATE TABLE IF NOT EXISTS colleges (
    id                  SERIAL PRIMARY KEY,
    college_name        VARCHAR(500) NOT NULL,
    college_type        VARCHAR(100),
    city                VARCHAR(100),
    state               VARCHAR(100),
    location            TEXT,
    
    tpo_name            VARCHAR(200),
    tpo_email           VARCHAR(200),
    tpo_phone           VARCHAR(15),
    
    director_name       VARCHAR(200),
    director_email      VARCHAR(200),
    director_phone      VARCHAR(15),
    
    principal_name      VARCHAR(200),
    principal_email     VARCHAR(200),
    principal_phone     VARCHAR(15),
    
    data_completeness   DECIMAL(5, 2),
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_colleges_name ON colleges(college_name);
CREATE INDEX IF NOT EXISTS idx_colleges_type ON colleges(college_type);
CREATE INDEX IF NOT EXISTS idx_colleges_city ON colleges(city);
CREATE INDEX IF NOT EXISTS idx_colleges_state ON colleges(state);

-- Full-text search index (PostgreSQL specific)
CREATE INDEX IF NOT EXISTS idx_colleges_search ON colleges 
    USING gin(to_tsvector('english', college_name || ' ' || COALESCE(city, '') || ' ' || COALESCE(college_type, '')));
"""
