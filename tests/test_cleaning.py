"""
Test Suite for College Analytics Dashboard
"""

import unittest
import pandas as pd
from app.cleaning.pipeline import DataCleaningPipeline
from app.config import RAW_CSV_PATH, CLEANED_CSV_PATH

class TestCleaningPipeline(unittest.TestCase):
    def setUp(self):
        self.pipeline = DataCleaningPipeline()

    def test_pipeline_execution(self):
        """Test if the pipeline runs without errors and produces output."""
        df = self.pipeline.run()
        self.assertIsNotNone(df)
        self.assertGreater(len(df), 0)
        self.assertIn("id", df.columns)
        self.assertIn("college_name", df.columns)
        self.assertIn("data_completeness", df.columns)

    def test_phone_normalization(self):
        """Test phone number cleaning logic."""
        test_cases = [
            ("98277 33933", "9827733933"),
            ("788-4088833", "7884088833"),
            ("+91-9876543210", "9876543210"),
            ("09876543210", "9876543210"),
        ]
        for input_val, expected in test_cases:
            result = self.pipeline._normalize_phone(input_val)
            self.assertEqual(result, expected)

if __name__ == "__main__":
    unittest.main()
