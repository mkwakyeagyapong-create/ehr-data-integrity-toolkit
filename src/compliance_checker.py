"""
ComplianceChecker — Validates EHR data against healthcare reporting
standards including UDS, QPP, and HEDIS requirements.

Author: Michael Kwakye Agyapong
"""

import json
import os
from typing import Dict, Any, List
from datetime import datetime


class ComplianceChecker:
    """
    Checks EHR data against healthcare reporting standards.

    Parameters
    ----------
    config : dict
        Toolkit configuration.
    facility_type : str
        Type of healthcare facility.
    """

    def __init__(self, config: dict, facility_type: str):
        self.config = config
        self.facility_type = facility_type
        self.rules = self._load_rules()

    def _load_rules(self) -> dict:
        rules_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "config", f"validation_rules_{self.facility_type}.json"
        )
        try:
            with open(rules_path, "r") as f:
                return json.load(f)
        except FileNotFoundError:
            return {}

    def check(self, df, standard: str = "auto") -> Dict[str, Any]:
        """
        Check data against reporting standard requirements.

        Parameters
        ----------
        df : pandas.DataFrame
            EHR dataset.
        standard : str
            Reporting standard to check against.

        Returns
        -------
        dict
            Compliance check results.
        """
        if standard == "auto":
            standard = self._auto_detect_standard()

        results = {
            "standard": standard,
            "facility_type": self.facility_type,
            "check_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_records": len(df),
            "field_coverage": {},
            "missing_required_fields": [],
            "compliance_score": 0.0,
            "recommendations": [],
        }

        # Get required fields for the standard
        reporting_fields = self._get_reporting_fields(standard)

        if not reporting_fields:
            results["recommendations"].append(
                f"No specific field requirements defined for standard '{standard}'. "
                f"Using general validation rules."
            )
            return results

        # Check field presence and population
        present = 0
        for field_name in reporting_fields:
            if field_name in df.columns:
                null_rate = df[field_name].isnull().mean()
                pop_rate = 1 - null_rate
                results["field_coverage"][field_name] = {
                    "present": True,
                    "population_rate": round(pop_rate * 100, 1),
                    "status": "PASS" if pop_rate >= 0.90 else "WARN" if pop_rate >= 0.75 else "FAIL",
                }
                if pop_rate >= 0.75:
                    present += 1
            else:
                results["field_coverage"][field_name] = {
                    "present": False,
                    "population_rate": 0.0,
                    "status": "MISSING",
                }
                results["missing_required_fields"].append(field_name)

        results["compliance_score"] = present / max(len(reporting_fields), 1) * 100

        # Generate recommendations
        for field_name, coverage in results["field_coverage"].items():
            if coverage["status"] == "MISSING":
                results["recommendations"].append(
                    f"Add '{field_name}' field to dataset — required for {standard} reporting."
                )
            elif coverage["status"] == "FAIL":
                results["recommendations"].append(
                    f"Improve population of '{field_name}' — currently "
                    f"{coverage['population_rate']}% (target: >=90%)."
                )

        return results

    def _auto_detect_standard(self) -> str:
        """Auto-detect the most relevant reporting standard."""
        standard_map = {
            "fqhc": "uds",
            "cah": "qpp",
            "ltc": "cms_quality_measures",
        }
        return standard_map.get(self.facility_type, "general")

    def _get_reporting_fields(self, standard: str) -> List[str]:
        """Get required fields for a reporting standard."""
        # Check for standard-specific field list in rules
        field_key_map = {
            "uds": "uds_reporting_fields",
            "qpp": "quality_reporting_fields",
            "cms_quality_measures": "quality_reporting_fields",
        }
        key = field_key_map.get(standard)
        if key and key in self.rules:
            return self.rules[key]

        # Fallback to required fields
        return [f["field"] for f in self.rules.get("required_fields", [])]
