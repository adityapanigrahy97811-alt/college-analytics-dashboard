"""
Database Loader
─────────────────────────────────────────────────────────────
Loads cleaned CSV data into the database (PostgreSQL or SQLite).
"""

import logging
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from app.config import CLEANED_CSV_PATH
from app.database.models import init_db, SessionLocal, College

logger = logging.getLogger(__name__)


def load_data_to_db(csv_path: Optional[Path] = None) -> int:
    """
    Load cleaned CSV data into the database.
    
    Returns:
        Number of records inserted.
    """
    csv_path = csv_path or CLEANED_CSV_PATH
    logger.info(f"📥 Loading data from {csv_path} into database...")

    # Initialize database tables
    init_db()

    # Read cleaned CSV
    df = pd.read_csv(csv_path, encoding="utf-8")
    df = df.replace({np.nan: None})

    session = SessionLocal()
    try:
        # Clear existing data (full refresh strategy)
        session.query(College).delete()
        session.commit()

        # Bulk insert
        records = []
        for _, row in df.iterrows():
            college = College(
                college_name=row.get("college_name"),
                college_type=row.get("college_type"),
                city=row.get("city"),
                state=row.get("state"),
                location=row.get("location"),
                tpo_name=row.get("tpo_name"),
                tpo_email=row.get("tpo_email"),
                tpo_phone=str(row["tpo_phone"]) if row.get("tpo_phone") else None,
                director_name=row.get("director_name"),
                director_email=row.get("director_email"),
                director_phone=str(row["director_phone"]) if row.get("director_phone") else None,
                principal_name=row.get("principal_name"),
                principal_email=row.get("principal_email"),
                principal_phone=str(row["principal_phone"]) if row.get("principal_phone") else None,
                data_completeness=row.get("data_completeness"),
            )
            records.append(college)

        session.bulk_save_objects(records)
        session.commit()

        count = session.query(College).count()
        logger.info(f"✅ Successfully loaded {count} records into database")
        return count

    except Exception as e:
        session.rollback()
        logger.error(f"❌ Error loading data: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = load_data_to_db()
    print(f"Loaded {count} records")
