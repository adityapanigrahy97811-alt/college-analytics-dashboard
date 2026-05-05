"""
Data Cleaning Pipeline
─────────────────────────────────────────────────────────────
Production-grade data cleaning module for the College Analytics Dashboard.
Handles all data quality issues: duplicate columns, missing values,
inconsistent formatting, invalid emails, messy phone numbers, etc.
"""

import re
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

import numpy as np
import pandas as pd

from app.config import (
    RAW_CSV_PATH,
    CLEANED_CSV_PATH,
    CLEANING_LOG_PATH,
    EMAIL_REGEX,
    PHONE_MIN_DIGITS,
    COLLEGE_TYPE_MAP,
    CLEANED_DATA_DIR,
)

# ─────────────────────────────────────────────────────────────
# Logger Setup
# ─────────────────────────────────────────────────────────────
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)


class DataCleaningPipeline:
    """
    End-to-end data cleaning pipeline for the college dataset.
    
    Pipeline Steps:
        1. Load raw CSV
        2. Standardize column names (rename duplicates)
        3. Remove duplicate rows
        4. Clean text fields (strip, title case)
        5. Validate and clean emails
        6. Clean phone numbers (10-digit standard)
        7. Normalize college types
        8. Standardize city names
        9. Handle missing values
        10. Save cleaned dataset + audit log
    """

    def __init__(self, input_path: Optional[Path] = None, output_path: Optional[Path] = None):
        self.input_path = input_path or RAW_CSV_PATH
        self.output_path = output_path or CLEANED_CSV_PATH
        self.log_path = CLEANING_LOG_PATH
        self.df: Optional[pd.DataFrame] = None
        self.cleaning_log: Dict[str, Any] = {
            "pipeline_start": None,
            "pipeline_end": None,
            "steps": [],
            "initial_shape": None,
            "final_shape": None,
            "data_quality_before": {},
            "data_quality_after": {},
        }

    # ─────────────────────────────────────────────────────────
    # Main Pipeline Runner
    # ─────────────────────────────────────────────────────────
    def run(self) -> pd.DataFrame:
        """Execute the full cleaning pipeline and return cleaned DataFrame."""
        self.cleaning_log["pipeline_start"] = datetime.now().isoformat()
        logger.info("🚀 Starting Data Cleaning Pipeline...")

        # Step 1: Load data
        self._load_data()

        # Step 2: Standardize column names
        self._standardize_columns()

        # Step 3: Remove duplicate rows
        self._remove_duplicates()

        # Step 4: Clean text fields
        self._clean_text_fields()

        # Step 5: Validate emails
        self._validate_emails()

        # Step 6: Clean phone numbers
        self._clean_phone_numbers()

        # Step 7: Normalize college types
        self._normalize_college_types()

        # Step 8: Standardize cities
        self._standardize_cities()

        # Step 9: Handle missing values
        self._handle_missing_values()

        # Step 10: Final quality checks and save
        self._finalize_and_save()

        self.cleaning_log["pipeline_end"] = datetime.now().isoformat()
        logger.info("✅ Data Cleaning Pipeline Complete!")

        return self.df

    # ─────────────────────────────────────────────────────────
    # Step 1: Load Raw CSV
    # ─────────────────────────────────────────────────────────
    def _load_data(self):
        """Load raw CSV file into a DataFrame."""
        logger.info("📂 Step 1: Loading raw dataset...")
        self.df = pd.read_csv(self.input_path, encoding="utf-8")
        self.cleaning_log["initial_shape"] = list(self.df.shape)
        self.cleaning_log["data_quality_before"] = {
            "total_rows": int(self.df.shape[0]),
            "total_columns": int(self.df.shape[1]),
            "null_counts": self.df.isnull().sum().to_dict(),
            "null_percentage": round(
                self.df.isnull().sum().sum() / (self.df.shape[0] * self.df.shape[1]) * 100, 2
            ),
        }
        self._log_step("load_data", f"Loaded {self.df.shape[0]} rows, {self.df.shape[1]} columns")

    # ─────────────────────────────────────────────────────────
    # Step 2: Standardize Column Names
    # ─────────────────────────────────────────────────────────
    def _standardize_columns(self):
        """
        Rename duplicate columns and standardize all column names.
        The raw CSV has duplicate columns: Email (×3), Phone Number (×3).
        """
        logger.info("🏷️  Step 2: Standardizing column names...")

        # Map positional columns to proper names based on dataset structure
        # Original order: College Name, Location, TPO Name, Email(TPO), Phone(TPO),
        #                 Director, Email(Dir), Phone(Dir), Principal, Email(Prin), Phone(Prin),
        #                 College Type, City
        new_columns = [
            "college_name",
            "location",
            "tpo_name",
            "tpo_email",
            "tpo_phone",
            "director_name",
            "director_email",
            "director_phone",
            "principal_name",
            "principal_email",
            "principal_phone",
            "college_type",
            "city",
        ]

        old_columns = self.df.columns.tolist()
        self.df.columns = new_columns

        self._log_step(
            "standardize_columns",
            f"Renamed {len(new_columns)} columns. Resolved 3 duplicate Email columns and 3 duplicate Phone columns.",
            {"old_columns": old_columns, "new_columns": new_columns},
        )

    # ─────────────────────────────────────────────────────────
    # Step 3: Remove Duplicates
    # ─────────────────────────────────────────────────────────
    def _remove_duplicates(self):
        """Remove exact duplicate rows."""
        logger.info("🔄 Step 3: Removing duplicate rows...")
        before = len(self.df)
        self.df = self.df.drop_duplicates().reset_index(drop=True)
        removed = before - len(self.df)
        self._log_step("remove_duplicates", f"Removed {removed} duplicate rows")

    # ─────────────────────────────────────────────────────────
    # Step 4: Clean Text Fields
    # ─────────────────────────────────────────────────────────
    def _clean_text_fields(self):
        """Strip whitespace and apply proper case to text columns."""
        logger.info("✂️  Step 4: Cleaning text fields...")

        text_columns = ["college_name", "location", "tpo_name", "director_name", "principal_name", "city"]

        for col in text_columns:
            if col in self.df.columns:
                # Strip leading/trailing whitespace
                self.df[col] = self.df[col].astype(str).str.strip()
                # Apply title case
                self.df[col] = self.df[col].apply(
                    lambda x: x.title() if x and x != "nan" and x != "None" else np.nan
                )

        # Clean email columns (lowercase, strip)
        email_columns = ["tpo_email", "director_email", "principal_email"]
        for col in email_columns:
            if col in self.df.columns:
                self.df[col] = (
                    self.df[col]
                    .astype(str)
                    .str.strip()
                    .str.lower()
                    .replace({"nan": np.nan, "none": np.nan, "": np.nan})
                )

        self._log_step("clean_text_fields", "Applied title case to names, lowercase to emails, stripped whitespace")

    # ─────────────────────────────────────────────────────────
    # Step 5: Validate Emails
    # ─────────────────────────────────────────────────────────
    def _validate_emails(self):
        """Validate email addresses using regex, set invalid ones to NaN."""
        logger.info("📧 Step 5: Validating email addresses...")

        email_columns = ["tpo_email", "director_email", "principal_email"]
        total_invalid = 0

        for col in email_columns:
            if col in self.df.columns:
                mask = self.df[col].notna()
                invalid_mask = mask & ~self.df[col].astype(str).str.match(EMAIL_REGEX, na=False)
                invalid_count = invalid_mask.sum()
                total_invalid += invalid_count

                if invalid_count > 0:
                    invalid_emails = self.df.loc[invalid_mask, col].tolist()
                    logger.warning(f"  ⚠️ {col}: {invalid_count} invalid emails found: {invalid_emails[:5]}...")
                    # Mark invalid emails as NaN
                    self.df.loc[invalid_mask, col] = np.nan

        self._log_step("validate_emails", f"Validated emails, marked {total_invalid} invalid as NaN")

    # ─────────────────────────────────────────────────────────
    # Step 6: Clean Phone Numbers
    # ─────────────────────────────────────────────────────────
    def _clean_phone_numbers(self):
        """
        Clean phone numbers: remove spaces, dashes, special characters.
        Convert to 10-digit standard Indian format.
        """
        logger.info("📱 Step 6: Cleaning phone numbers...")

        phone_columns = ["tpo_phone", "director_phone", "principal_phone"]
        total_cleaned = 0

        for col in phone_columns:
            if col in self.df.columns:
                self.df[col] = self.df[col].apply(self._normalize_phone)
                total_cleaned += self.df[col].notna().sum()

        self._log_step("clean_phone_numbers", f"Cleaned phone numbers across {len(phone_columns)} columns, {total_cleaned} valid numbers retained")

    @staticmethod
    def _normalize_phone(value) -> Optional[str]:
        """
        Normalize a single phone number value.
        
        Handles formats like:
          - 98277 33933
          - 788-4088833
          - 98277-33933
          - 771-2577267
          - +91-9876543210
        """
        if pd.isna(value) or str(value).strip() in ("nan", "None", ""):
            return np.nan

        # Remove all non-digit characters
        digits = re.sub(r"\D", "", str(value))

        # Remove country code prefix (91 for India)
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        elif len(digits) == 11 and digits.startswith("0"):
            digits = digits[1:]

        # Validate: must be 10 digits for Indian numbers
        if len(digits) == 10 and digits[0] in "6789":
            return digits
        # Accept landline numbers (starting with specific area codes)
        elif len(digits) >= 10 and len(digits) <= 11:
            return digits[-10:]

        return np.nan

    # ─────────────────────────────────────────────────────────
    # Step 7: Normalize College Types
    # ─────────────────────────────────────────────────────────
    def _normalize_college_types(self):
        """Normalize college type categories using the mapping from config."""
        logger.info("🏫 Step 7: Normalizing college types...")

        before_unique = self.df["college_type"].nunique()

        # Clean and strip
        self.df["college_type"] = (
            self.df["college_type"]
            .astype(str)
            .str.strip()
            .replace({"nan": np.nan, "None": np.nan, "": np.nan})
        )

        # Apply normalization mapping
        self.df["college_type"] = self.df["college_type"].apply(
            lambda x: COLLEGE_TYPE_MAP.get(str(x).lower().strip(), x) if pd.notna(x) else x
        )

        after_unique = self.df["college_type"].nunique()

        self._log_step(
            "normalize_college_types",
            f"Reduced college types from {before_unique} to {after_unique} categories",
        )

    # ─────────────────────────────────────────────────────────
    # Step 8: Standardize Cities
    # ─────────────────────────────────────────────────────────
    def _standardize_cities(self):
        """Standardize city names, merge duplicates, and extract proper city from location."""
        logger.info("🏙️  Step 8: Standardizing city names...")

        # City normalization mapping
        city_map = {
            "chhattisgarh": "Raipur",  # State name used as city → default to capital
            "raipur,chhattisgarh": "Raipur",
            "raipur, chhattisgarh": "Raipur",
            "risail,bhilali": "Bhilai",
            "bhilai nagar": "Bhilai",
            "bhilai-3,durg": "Bhilai",
            "jamul, durg": "Durg",
            "utai (durg district)": "Durg",
            "nandini nagar": "Durg",
            "naya raipur": "Naya Raipur",
        }

        self.df["city"] = self.df["city"].astype(str).str.strip()
        self.df["city"] = self.df["city"].replace({"nan": np.nan, "None": np.nan})

        # Apply city mapping (case-insensitive)
        self.df["city"] = self.df["city"].apply(
            lambda x: city_map.get(str(x).lower().strip(), x.title() if pd.notna(x) and x != np.nan else x)
            if pd.notna(x)
            else x
        )

        # Extract state from location if available
        self.df["state"] = "Chhattisgarh"  # All colleges are in Chhattisgarh based on dataset

        self._log_step("standardize_cities", f"Standardized city names, {self.df['city'].nunique()} unique cities")

    # ─────────────────────────────────────────────────────────
    # Step 9: Handle Missing Values
    # ─────────────────────────────────────────────────────────
    def _handle_missing_values(self):
        """Handle remaining missing values intelligently."""
        logger.info("🔧 Step 9: Handling missing values...")

        # Fill missing college types with 'Unknown'
        self.df["college_type"] = self.df["college_type"].fillna("Unknown")

        # Fill missing city by trying to extract from location
        for idx in self.df[self.df["city"].isna()].index:
            location = self.df.at[idx, "location"]
            if pd.notna(location):
                # Try to extract city from location string
                parts = str(location).split(",")
                if len(parts) >= 2:
                    # Usually city is the 3rd or 4th from the end
                    for part in reversed(parts):
                        cleaned = part.strip().title()
                        if cleaned and cleaned.lower() not in ("chhattisgarh", "india", "nan") and not re.search(r"\d{6}", cleaned):
                            self.df.at[idx, "city"] = cleaned
                            break

        # Fill remaining missing cities
        self.df["city"] = self.df["city"].fillna("Unknown")

        # Track missing data for the heatmap
        null_counts = self.df.isnull().sum()
        self._log_step(
            "handle_missing_values",
            f"Remaining nulls: {null_counts.sum()} total across all columns",
            {"null_counts": null_counts.to_dict()},
        )

    # ─────────────────────────────────────────────────────────
    # Step 10: Finalize and Save
    # ─────────────────────────────────────────────────────────
    def _finalize_and_save(self):
        """Run final quality checks and save the cleaned dataset."""
        logger.info("💾 Step 10: Finalizing and saving cleaned dataset...")

        # Add metadata columns
        self.df["data_completeness"] = (
            self.df.notna().sum(axis=1) / len(self.df.columns) * 100
        ).round(2)

        self.df["id"] = range(1, len(self.df) + 1)

        # Reorder columns
        col_order = [
            "id", "college_name", "college_type", "city", "state", "location",
            "tpo_name", "tpo_email", "tpo_phone",
            "director_name", "director_email", "director_phone",
            "principal_name", "principal_email", "principal_phone",
            "data_completeness",
        ]
        self.df = self.df[col_order]

        # Save cleaned CSV
        CLEANED_DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.df.to_csv(self.output_path, index=False, encoding="utf-8")

        # Record final quality stats
        self.cleaning_log["final_shape"] = list(self.df.shape)
        self.cleaning_log["data_quality_after"] = {
            "total_rows": int(self.df.shape[0]),
            "total_columns": int(self.df.shape[1]),
            "null_counts": self.df.isnull().sum().to_dict(),
            "null_percentage": round(
                self.df.isnull().sum().sum() / (self.df.shape[0] * self.df.shape[1]) * 100, 2
            ),
            "avg_completeness": round(float(self.df["data_completeness"].mean()), 2),
        }

        # Save cleaning log
        with open(self.log_path, "w", encoding="utf-8") as f:
            json.dump(self.cleaning_log, f, indent=2, default=str)

        self._log_step("finalize_and_save", f"Saved cleaned dataset ({self.df.shape[0]} rows) to {self.output_path}")

    # ─────────────────────────────────────────────────────────
    # Utility: Log Step
    # ─────────────────────────────────────────────────────────
    def _log_step(self, step_name: str, description: str, details: Dict = None):
        """Log a pipeline step."""
        step_info = {
            "step": step_name,
            "description": description,
            "timestamp": datetime.now().isoformat(),
        }
        if details:
            step_info["details"] = details
        self.cleaning_log["steps"].append(step_info)
        logger.info(f"  ✔ {description}")


# ─────────────────────────────────────────────────────────────
# Standalone execution
# ─────────────────────────────────────────────────────────────
def run_pipeline(input_path: Optional[str] = None, output_path: Optional[str] = None) -> pd.DataFrame:
    """Run the data cleaning pipeline (convenience function)."""
    pipeline = DataCleaningPipeline(
        input_path=Path(input_path) if input_path else None,
        output_path=Path(output_path) if output_path else None,
    )
    return pipeline.run()


if __name__ == "__main__":
    df_cleaned = run_pipeline()
    print(f"\n📊 Cleaned dataset shape: {df_cleaned.shape}")
    print(f"📊 Columns: {df_cleaned.columns.tolist()}")
    print(f"📊 Sample:\n{df_cleaned.head()}")
