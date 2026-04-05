"""
Tests for EHR Data Integrity Toolkit.

Author: Michael Kwakye Agyapong
"""

import unittest
import sys
import os
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.toolkit import EHRIntegrityToolkit
from src.data_validator import DataValidator, ValidationResult
from src.data_profiler import DataProfiler
from src.quality_scorer import QualityScorer
from src.deidentifier import Deidentifier


def create_sample_ltc_data(n=50):
    """Create sample LTC dataset for testing."""
    np.random.seed(42)
    data = {
        "patient_id": [f"RES-{i:04d}" for i in range(n)],
        "admission_date": pd.date_range("2024-01-01", periods=n, freq="3D").strftime("%Y-%m-%d").tolist(),
        "date_of_birth": pd.date_range("1930-01-01", periods=n, freq="120D").strftime("%Y-%m-%d").tolist(),
        "gender": np.random.choice(["M", "F"], n).tolist(),
        "primary_diagnosis": np.random.choice(
            ["I50.9", "E11.9", "I10", "N18.3", "J44.1", "F03.90", None],
            n, p=[0.15, 0.15, 0.2, 0.1, 0.1, 0.1, 0.2]
        ).tolist(),
        "attending_provider": [f"DR-{np.random.randint(100, 999)}" for _ in range(n)],
        "insurance_type": np.random.choice(
            ["Medicare_A", "Medicare_B", "Medicaid", "Private"],
            n, p=[0.4, 0.2, 0.3, 0.1]
        ).tolist(),
        "care_plan_date": pd.date_range("2024-06-01", periods=n, freq="2D").strftime("%Y-%m-%d").tolist(),
        "functional_status": np.random.choice(
            ["Independent", "Modified Independent", "Supervision", "Limited Assist",
             "Extensive Assist", "Total Dependence", None],
            n, p=[0.1, 0.1, 0.15, 0.2, 0.15, 0.1, 0.2]
        ).tolist(),
        "medication_count": np.random.randint(0, 20, n).tolist(),
    }
    return pd.DataFrame(data)


class TestDataProfiler(unittest.TestCase):
    """Test data profiling capabilities."""

    def setUp(self):
        self.config = {"quality_dimensions": {}}
        self.profiler = DataProfiler(self.config, "ltc")
        self.df = create_sample_ltc_data()

    def test_profile_basic(self):
        profile = self.profiler.profile(self.df)
        self.assertEqual(profile["dataset_summary"]["total_records"], 50)
        self.assertEqual(profile["dataset_summary"]["total_fields"], 10)

    def test_profile_field_profiles(self):
        profile = self.profiler.profile(self.df)
        self.assertIn("patient_id", profile["field_profiles"])
        self.assertIn("null_count", profile["field_profiles"]["patient_id"])

    def test_profile_completeness(self):
        profile = self.profiler.profile(self.df)
        completeness = profile["completeness_summary"]
        self.assertGreater(completeness["overall_completeness_pct"], 0)
        self.assertLessEqual(completeness["overall_completeness_pct"], 100)

    def test_profile_summary_text(self):
        profile = self.profiler.profile(self.df)
        summary = self.profiler.summary(profile)
        self.assertIn("DATASET PROFILE", summary)
        self.assertIn("50", summary)


class TestDataValidator(unittest.TestCase):
    """Test data validation capabilities."""

    def setUp(self):
        self.config = {}
        self.validator = DataValidator(self.config, "ltc")
        self.df = create_sample_ltc_data()

    def test_validate_returns_result(self):
        result = self.validator.validate(self.df)
        self.assertIsInstance(result, ValidationResult)
        self.assertEqual(result.total_records, 50)

    def test_validate_detects_nulls(self):
        result = self.validator.validate(self.df)
        # primary_diagnosis has ~20% null rate
        null_issues = [i for i in result.issues if i.rule == "required_field_null"
                       and i.field == "primary_diagnosis"]
        self.assertGreater(len(null_issues), 0)

    def test_validate_pass_rate(self):
        result = self.validator.validate(self.df)
        self.assertGreaterEqual(result.pass_rate, 0)
        self.assertLessEqual(result.pass_rate, 100)

    def test_validate_summary_text(self):
        result = self.validator.validate(self.df)
        summary = result.summary()
        self.assertIn("VALIDATION RESULTS", summary)

    def test_validate_issues_by_severity(self):
        result = self.validator.validate(self.df)
        self.assertIsInstance(result.issues_by_severity, dict)

    def test_validate_empty_dataframe(self):
        empty_df = pd.DataFrame()
        result = self.validator.validate(empty_df)
        self.assertEqual(result.total_records, 0)

    def test_validate_clean_data(self):
        # Create perfectly clean data
        clean_df = pd.DataFrame({
            "patient_id": ["P001", "P002"],
            "admission_date": ["2025-01-01", "2025-01-02"],
            "date_of_birth": ["1940-05-15", "1935-08-20"],
            "gender": ["M", "F"],
            "primary_diagnosis": ["I50.9", "E11.9"],
            "attending_provider": ["DR-001", "DR-002"],
            "insurance_type": ["Medicare_A", "Medicaid"],
            "care_plan_date": ["2025-01-05", "2025-01-06"],
            "functional_status": ["Limited Assist", "Supervision"],
            "medication_count": [8, 5],
        })
        result = self.validator.validate(clean_df)
        self.assertEqual(result.total_records, 2)


class TestQualityScorer(unittest.TestCase):
    """Test quality scoring."""

    def setUp(self):
        self.config = {
            "quality_dimensions": {
                "completeness": {"weight": 0.25},
                "accuracy": {"weight": 0.20},
                "consistency": {"weight": 0.20},
                "timeliness": {"weight": 0.15},
                "validity": {"weight": 0.10},
                "uniqueness": {"weight": 0.10},
            }
        }
        self.scorer = QualityScorer(self.config)

    def test_score_basic(self):
        df = create_sample_ltc_data()
        profiler = DataProfiler({}, "ltc")
        validator = DataValidator({}, "ltc")
        profile = profiler.profile(df)
        validation = validator.validate(df)
        quality = self.scorer.score(df, validation, profile)

        self.assertIn("composite_score", quality)
        self.assertIn("dimension_scores", quality)
        self.assertGreaterEqual(quality["composite_score"], 0)
        self.assertLessEqual(quality["composite_score"], 100)

    def test_score_all_dimensions_present(self):
        df = create_sample_ltc_data()
        profiler = DataProfiler({}, "ltc")
        validator = DataValidator({}, "ltc")
        profile = profiler.profile(df)
        validation = validator.validate(df)
        quality = self.scorer.score(df, validation, profile)

        expected_dims = ["completeness", "accuracy", "consistency",
                         "timeliness", "validity", "uniqueness"]
        for dim in expected_dims:
            self.assertIn(dim, quality["dimension_scores"])


class TestDeidentifier(unittest.TestCase):
    """Test de-identification capabilities."""

    def setUp(self):
        self.deid = Deidentifier({"deidentification": {"enabled": True}})

    def test_remove_phi_fields(self):
        df = pd.DataFrame({
            "patient_id": ["P001"],
            "patient_name": ["John Smith"],
            "ssn": ["123-45-6789"],
            "primary_diagnosis": ["I50.9"],
        })
        clean = self.deid.deidentify_dataframe(df)
        self.assertNotIn("patient_name", clean.columns)
        self.assertNotIn("ssn", clean.columns)
        self.assertIn("primary_diagnosis", clean.columns)

    def test_hash_identifiers(self):
        df = pd.DataFrame({
            "patient_id": ["P001", "P002"],
            "primary_diagnosis": ["I50.9", "E11.9"],
        })
        clean = self.deid.deidentify_dataframe(df)
        self.assertIn("patient_id", clean.columns)
        self.assertNotEqual(clean["patient_id"].iloc[0], "P001")
        # Hashed values should be consistent
        self.assertEqual(len(clean["patient_id"].iloc[0]), 16)

    def test_phi_risk_assessment(self):
        df = pd.DataFrame({
            "patient_id": ["P001"],
            "patient_name": ["John Smith"],
            "primary_diagnosis": ["I50.9"],
        })
        risk = self.deid.get_phi_risk_assessment(df)
        self.assertIn("patient_name", risk)
        self.assertIn("HIGH", risk["patient_name"])

    def test_disabled(self):
        deid = Deidentifier({"deidentification": {"enabled": False}})
        df = pd.DataFrame({"patient_name": ["John"]})
        clean = deid.deidentify_dataframe(df)
        self.assertIn("patient_name", clean.columns)


class TestEHRIntegrityToolkit(unittest.TestCase):
    """Integration tests for the full toolkit."""

    def setUp(self):
        self.toolkit = EHRIntegrityToolkit(facility_type="ltc")
        # Create and save sample data
        self.df = create_sample_ltc_data()
        os.makedirs("test_data", exist_ok=True)
        self.test_file = "test_data/test_patients.csv"
        self.df.to_csv(self.test_file, index=False)

    def test_validate(self):
        results = self.toolkit.validate(self.test_file)
        self.assertIsInstance(results, ValidationResult)
        self.assertEqual(results.total_records, 50)

    def test_profile(self):
        profile = self.toolkit.profile_dataset(self.test_file)
        self.assertIn("dataset_summary", profile)
        self.assertEqual(profile["dataset_summary"]["total_records"], 50)

    def test_score_quality(self):
        quality = self.toolkit.score_quality(self.test_file)
        self.assertIn("composite_score", quality)

    def test_facility_types(self):
        for ftype in ["ltc", "fqhc", "cah"]:
            toolkit = EHRIntegrityToolkit(facility_type=ftype)
            self.assertEqual(toolkit.facility_type, ftype)

    def test_invalid_facility_type(self):
        with self.assertRaises(ValueError):
            EHRIntegrityToolkit(facility_type="invalid")

    def tearDown(self):
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        if os.path.exists("test_data"):
            os.rmdir("test_data")


if __name__ == "__main__":
    unittest.main()
