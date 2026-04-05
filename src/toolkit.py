"""
EHRIntegrityToolkit — Main entry point for EHR data validation,
quality scoring, and integrity monitoring.

Provides a unified interface for all toolkit capabilities,
configured for specific healthcare facility types (LTC, FQHC, CAH).

Author: Michael Kwakye Agyapong
"""

import yaml
import os
from datetime import datetime
from typing import Optional, Dict, Any, List

from .data_profiler import DataProfiler
from .data_validator import DataValidator
from .quality_scorer import QualityScorer
from .compliance_checker import ComplianceChecker
from .integrity_monitor import IntegrityMonitor
from .deidentifier import Deidentifier
from .report_generator import ReportGenerator


class EHRIntegrityToolkit:
    """
    Main toolkit class providing unified access to all EHR data
    integrity capabilities.

    Parameters
    ----------
    facility_type : str
        Type of healthcare facility ('ltc', 'fqhc', or 'cah').
    config_path : str, optional
        Path to YAML configuration file.

    Example
    -------
    >>> toolkit = EHRIntegrityToolkit(facility_type="ltc")
    >>> results = toolkit.validate("patient_records.csv")
    >>> print(results.summary())
    """

    SUPPORTED_TYPES = ["ltc", "fqhc", "cah"]

    def __init__(self, facility_type: str = "ltc", config_path: str = None):
        if facility_type not in self.SUPPORTED_TYPES:
            raise ValueError(
                f"Unsupported facility type: {facility_type}. "
                f"Supported: {self.SUPPORTED_TYPES}"
            )

        self.facility_type = facility_type

        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                "config", "settings.yaml"
            )
        self.config = self._load_config(config_path)

        # Initialize modules
        self.profiler = DataProfiler(self.config, facility_type)
        self.validator = DataValidator(self.config, facility_type)
        self.scorer = QualityScorer(self.config)
        self.compliance = ComplianceChecker(self.config, facility_type)
        self.monitor = IntegrityMonitor(self.config)
        self.deidentifier = Deidentifier(self.config)
        self.reporter = ReportGenerator(self.config)

    def _load_config(self, config_path: str) -> dict:
        try:
            with open(config_path, "r") as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            return self._default_config()

    def _default_config(self) -> dict:
        return {
            "facility_profiles": {
                "ltc": {"target_quality_score": 85},
                "fqhc": {"target_quality_score": 90},
                "cah": {"target_quality_score": 85},
            },
            "quality_dimensions": {
                "completeness": {"weight": 0.25},
                "accuracy": {"weight": 0.20},
                "consistency": {"weight": 0.20},
                "timeliness": {"weight": 0.15},
                "validity": {"weight": 0.10},
                "uniqueness": {"weight": 0.10},
            },
            "monitoring": {
                "alert_threshold": 10,
                "trend_window_days": 90,
            },
            "deidentification": {"enabled": True},
        }

    def profile_dataset(self, input_path: str) -> "DataProfile":
        """
        Profile an EHR dataset to understand its structure and content.

        Parameters
        ----------
        input_path : str
            Path to CSV or JSON data file.

        Returns
        -------
        DataProfile
            Dataset profile with field-level statistics.
        """
        import pandas as pd
        df = pd.read_csv(input_path) if input_path.endswith(".csv") else pd.read_json(input_path)
        return self.profiler.profile(df)

    def validate(self, input_path: str) -> "ValidationResult":
        """
        Validate EHR data against facility-specific rules.

        Parameters
        ----------
        input_path : str
            Path to CSV or JSON data file.

        Returns
        -------
        ValidationResult
            Validation results with issue details.
        """
        import pandas as pd
        df = pd.read_csv(input_path) if input_path.endswith(".csv") else pd.read_json(input_path)
        return self.validator.validate(df)

    def score_quality(self, input_path: str) -> "QualityReport":
        """
        Compute data quality scores across six dimensions.

        Parameters
        ----------
        input_path : str
            Path to data file.

        Returns
        -------
        QualityReport
            Quality scores with dimension breakdown.
        """
        import pandas as pd
        df = pd.read_csv(input_path) if input_path.endswith(".csv") else pd.read_json(input_path)
        validation = self.validator.validate(df)
        profile = self.profiler.profile(df)
        return self.scorer.score(df, validation, profile)

    def check_compliance(self, input_path: str, standard: str = "auto") -> "ComplianceResult":
        """
        Check data against healthcare reporting standards.

        Parameters
        ----------
        input_path : str
            Path to data file.
        standard : str
            Reporting standard ('uds', 'qpp', 'hedis', or 'auto').

        Returns
        -------
        ComplianceResult
            Compliance check results.
        """
        import pandas as pd
        df = pd.read_csv(input_path) if input_path.endswith(".csv") else pd.read_json(input_path)
        return self.compliance.check(df, standard)

    def generate_dashboard(self, results: Any, output: str = "reports/dashboard.html"):
        """Generate an HTML quality dashboard from results."""
        return self.reporter.generate_html_dashboard(results, output)

    def deidentify_dataset(self, input_path: str, output_path: str) -> str:
        """
        De-identify a dataset by removing PHI fields.

        Parameters
        ----------
        input_path : str
            Path to input data file.
        output_path : str
            Path for de-identified output.

        Returns
        -------
        str
            Path to de-identified file.
        """
        import pandas as pd
        df = pd.read_csv(input_path) if input_path.endswith(".csv") else pd.read_json(input_path)
        df_clean = self.deidentifier.deidentify_dataframe(df)
        df_clean.to_csv(output_path, index=False)
        return output_path

    def full_analysis(self, input_path: str, output_dir: str = "reports") -> Dict[str, Any]:
        """
        Run the complete analysis pipeline: profile, validate, score,
        and generate reports.

        Parameters
        ----------
        input_path : str
            Path to data file.
        output_dir : str
            Directory for output reports.

        Returns
        -------
        dict
            Complete analysis results.
        """
        import pandas as pd
        os.makedirs(output_dir, exist_ok=True)

        print(f"EHR Data Integrity Analysis")
        print(f"Facility Type: {self.facility_type.upper()}")
        print(f"Input: {input_path}")
        print("=" * 50)

        # Load data
        df = pd.read_csv(input_path) if input_path.endswith(".csv") else pd.read_json(input_path)
        print(f"Records loaded: {len(df)}")

        # Profile
        print("Step 1/4: Profiling dataset...")
        profile = self.profiler.profile(df)

        # Validate
        print("Step 2/4: Validating data integrity...")
        validation = self.validator.validate(df)

        # Score
        print("Step 3/4: Computing quality scores...")
        quality = self.scorer.score(df, validation, profile)

        # Report
        print("Step 4/4: Generating reports...")
        self.reporter.generate_json_report(
            {"profile": profile, "validation": validation, "quality": quality},
            os.path.join(output_dir, "full_analysis.json")
        )

        print(f"\nAnalysis complete. Reports saved to: {output_dir}")
        return {
            "profile": profile,
            "validation": validation,
            "quality": quality,
        }
