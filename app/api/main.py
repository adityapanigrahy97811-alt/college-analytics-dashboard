"""
FastAPI Application
─────────────────────────────────────────────────────────────
Production-grade REST API for College Analytics Dashboard.
Provides endpoints for colleges, search, metrics, and filters.
"""

import logging
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import func, case, distinct
from sqlalchemy.orm import Session

from app.config import API_TITLE, API_VERSION, API_DESCRIPTION
from app.database.models import get_db, College, init_db

# ─────────────────────────────────────────────────────────────
# Logger
# ─────────────────────────────────────────────────────────────
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# Pydantic Schemas
# ─────────────────────────────────────────────────────────────

class CollegeResponse(BaseModel):
    id: int
    college_name: str
    college_type: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    location: Optional[str] = None
    tpo_name: Optional[str] = None
    tpo_email: Optional[str] = None
    tpo_phone: Optional[str] = None
    director_name: Optional[str] = None
    director_email: Optional[str] = None
    director_phone: Optional[str] = None
    principal_name: Optional[str] = None
    principal_email: Optional[str] = None
    principal_phone: Optional[str] = None
    data_completeness: Optional[float] = None

    class Config:
        from_attributes = True


class MetricsResponse(BaseModel):
    total_colleges: int
    private_colleges: int
    government_colleges: int
    unique_cities: int
    total_tpo_contacts: int
    total_directors: int
    total_principals: int
    data_completeness_avg: float
    colleges_with_email: int
    colleges_with_phone: int


class FilterOptionsResponse(BaseModel):
    cities: List[str]
    college_types: List[str]
    tpo_names: List[str]
    directors: List[str]
    principals: List[str]


class PaginatedResponse(BaseModel):
    data: List[CollegeResponse]
    total: int
    page: int
    per_page: int
    total_pages: int


# ─────────────────────────────────────────────────────────────
# FastAPI App
# ─────────────────────────────────────────────────────────────

app = FastAPI(
    title=API_TITLE,
    version=API_VERSION,
    description=API_DESCRIPTION,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS - Allow dashboard to access API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    init_db()
    logger.info("🚀 College Analytics API started successfully")


# ─────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": API_TITLE,
        "version": API_VERSION,
    }


@app.get("/colleges", response_model=PaginatedResponse, tags=["Colleges"])
async def get_colleges(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(25, ge=1, le=100, description="Records per page"),
    city: Optional[str] = Query(None, description="Filter by city"),
    college_type: Optional[str] = Query(None, description="Filter by college type"),
    sort_by: Optional[str] = Query("college_name", description="Sort by field"),
    sort_order: Optional[str] = Query("asc", description="Sort order (asc/desc)"),
    db: Session = Depends(get_db),
):
    """
    Get paginated list of colleges with optional filters.
    
    Supports filtering by city and college type, with sorting.
    """
    query = db.query(College)

    # Apply filters
    if city:
        query = query.filter(College.city.ilike(f"%{city}%"))
    if college_type:
        query = query.filter(College.college_type.ilike(f"%{college_type}%"))

    # Get total count
    total = query.count()

    # Apply sorting
    sort_column = getattr(College, sort_by, College.college_name)
    if sort_order == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * per_page
    colleges = query.offset(offset).limit(per_page).all()

    total_pages = (total + per_page - 1) // per_page

    return PaginatedResponse(
        data=[CollegeResponse.model_validate(c) for c in colleges],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
    )


@app.get("/search", response_model=List[CollegeResponse], tags=["Search"])
async def search_colleges(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(20, ge=1, le=100, description="Max results"),
    db: Session = Depends(get_db),
):
    """
    Search colleges by name, city, TPO name, director, or principal.
    """
    search_term = f"%{q}%"
    results = (
        db.query(College)
        .filter(
            College.college_name.ilike(search_term)
            | College.city.ilike(search_term)
            | College.tpo_name.ilike(search_term)
            | College.director_name.ilike(search_term)
            | College.principal_name.ilike(search_term)
        )
        .limit(limit)
        .all()
    )
    return [CollegeResponse.model_validate(c) for c in results]


@app.get("/metrics", response_model=MetricsResponse, tags=["Metrics"])
async def get_metrics(db: Session = Depends(get_db)):
    """
    Get KPI metrics for the dashboard.
    
    Returns aggregate statistics about the college dataset.
    """
    total = db.query(func.count(College.id)).scalar()
    
    private = db.query(func.count(College.id)).filter(
        College.college_type.ilike("%private%")
    ).scalar()
    
    government = db.query(func.count(College.id)).filter(
        College.college_type.ilike("%government%")
    ).scalar()
    
    unique_cities = db.query(func.count(distinct(College.city))).scalar()
    
    tpo_contacts = db.query(func.count(College.id)).filter(
        College.tpo_name.isnot(None)
    ).scalar()
    
    directors = db.query(func.count(College.id)).filter(
        College.director_name.isnot(None)
    ).scalar()
    
    principals = db.query(func.count(College.id)).filter(
        College.principal_name.isnot(None)
    ).scalar()
    
    avg_completeness = db.query(func.avg(College.data_completeness)).scalar() or 0.0
    
    with_email = db.query(func.count(College.id)).filter(
        (College.tpo_email.isnot(None))
        | (College.director_email.isnot(None))
        | (College.principal_email.isnot(None))
    ).scalar()
    
    with_phone = db.query(func.count(College.id)).filter(
        (College.tpo_phone.isnot(None))
        | (College.director_phone.isnot(None))
        | (College.principal_phone.isnot(None))
    ).scalar()

    return MetricsResponse(
        total_colleges=total,
        private_colleges=private,
        government_colleges=government,
        unique_cities=unique_cities,
        total_tpo_contacts=tpo_contacts,
        total_directors=directors,
        total_principals=principals,
        data_completeness_avg=round(avg_completeness, 2),
        colleges_with_email=with_email,
        colleges_with_phone=with_phone,
    )


@app.get("/filters", response_model=FilterOptionsResponse, tags=["Filters"])
async def get_filter_options(db: Session = Depends(get_db)):
    """
    Get all available filter options for the dashboard dropdowns.
    """
    cities = [
        r[0] for r in db.query(distinct(College.city))
        .filter(College.city.isnot(None))
        .order_by(College.city)
        .all()
    ]

    college_types = [
        r[0] for r in db.query(distinct(College.college_type))
        .filter(College.college_type.isnot(None))
        .order_by(College.college_type)
        .all()
    ]

    tpo_names = [
        r[0] for r in db.query(distinct(College.tpo_name))
        .filter(College.tpo_name.isnot(None))
        .order_by(College.tpo_name)
        .all()
    ]

    directors = [
        r[0] for r in db.query(distinct(College.director_name))
        .filter(College.director_name.isnot(None))
        .order_by(College.director_name)
        .all()
    ]

    principals = [
        r[0] for r in db.query(distinct(College.principal_name))
        .filter(College.principal_name.isnot(None))
        .order_by(College.principal_name)
        .all()
    ]

    return FilterOptionsResponse(
        cities=cities,
        college_types=college_types,
        tpo_names=tpo_names,
        directors=directors,
        principals=principals,
    )


@app.get("/colleges/{college_id}", response_model=CollegeResponse, tags=["Colleges"])
async def get_college_by_id(college_id: int, db: Session = Depends(get_db)):
    """Get a single college by ID."""
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")
    return CollegeResponse.model_validate(college)


@app.get("/analytics/type-distribution", tags=["Analytics"])
async def get_type_distribution(db: Session = Depends(get_db)):
    """Get college type distribution for donut chart."""
    results = (
        db.query(College.college_type, func.count(College.id).label("count"))
        .group_by(College.college_type)
        .order_by(func.count(College.id).desc())
        .all()
    )
    return [{"type": r[0], "count": r[1]} for r in results]


@app.get("/analytics/city-distribution", tags=["Analytics"])
async def get_city_distribution(
    limit: int = Query(15, description="Top N cities"),
    db: Session = Depends(get_db),
):
    """Get top cities by college count for bar chart."""
    results = (
        db.query(College.city, func.count(College.id).label("count"))
        .group_by(College.city)
        .order_by(func.count(College.id).desc())
        .limit(limit)
        .all()
    )
    return [{"city": r[0], "count": r[1]} for r in results]


@app.get("/analytics/email-domains", tags=["Analytics"])
async def get_email_domains(db: Session = Depends(get_db)):
    """Get top email domains used by TPOs."""
    colleges = db.query(College.tpo_email).filter(College.tpo_email.isnot(None)).all()
    
    domain_counts = {}
    for (email,) in colleges:
        if email and "@" in email:
            domain = email.split("@")[1]
            domain_counts[domain] = domain_counts.get(domain, 0) + 1

    sorted_domains = sorted(domain_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    return [{"domain": d[0], "count": d[1]} for d in sorted_domains]
