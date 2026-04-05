"""
DataProfiler — Analyzes EHR dataset structure, completeness,
and statistical properties.

Author: Michael Kwakye Agyapong
"""

import json
import os
from typing import Dict, Any, List, Optional
from datetime import datetime


class DataProfiler:
    """
    Profiles EHR datasets to understand structure, completeness,
    and data distributions.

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
            return {"required_fields": [], "recommended_fields": []}

    def profile(self, df) -> Dict[str, Any]:
        """
        Generate a comprehensive profile of the dataset.

        Parameters
        ----------
        df : pandas.DataFrame
            The EHR dataset to profile.

        Returns
        -------
        dict
            Dataset profile with field-level statistics.
        """
        profile = {
            "dataset_summary": {
                "total_records": len(df),
                "total_fields": len(df.columns),
                "fields": list(df.columns),
                "profile_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "facility_type": self.facility_type,
            },
            "field_profiles": {},
            "completeness_summary": {},
            "required_field_coverage": {},
        }

        # Profile each field
        for col in df.columns:
            field_profile = self._profile_field(df, col)
            profile["field_profiles"][col] = field_profile

        # Check required field coverage
        required = [f["field"] for f in self.rules.get("required_fields", [])]
        present = [f for f in required if f in df.columns]
        missing = [f for f in required if f not in df.columns]

        profile["required_field_coverage"] = {
            "required_count": len(required),
            "present_count": len(present),
            "missing_count": len(missing),
            "coverage_pct": len(present) / max(len(required), 1) * 100,
            "missing_fields": missing,
        }

        # Overall completeness
        total_cells = len(df) * len(df.columns)
        null_cells = df.isnull().sum().sum()
        profile["completeness_summary"] = {
            "total_cells": int(total_cells),
            "populated_cells": int(total_cells - null_cells),
            "null_cells": int(null_cells),
            "overall_completeness_pct": (1 - null_cells / max(total_cells, 1)) * 100,
        }

        return profile

    def _profile_field(self, df, col: str) -> Dict[str, Any]:
        """Profile a single field."""
        series = df[col]
        total = len(series)
        null_count = int(series.isnull().sum())
        non_null = total - null_count

        profile = {
            "data_type": str(series.dtype),
            "total_values": total,
            "null_count": null_count,
            "non_null_count": non_null,
            "null_pct": null_count / max(total, 1) * 100,
            "unique_count": int(series.nunique()),
            "unique_pct": series.nunique() / max(non_null, 1) * 100,
        }

        # Type-specific statistics
        if series.dtype in ["int64", "float64"]:
            profile["min"] = float(series.min()) if non_null > 0 else None
            profile["max"] = float(series.max()) if non_null > 0 else None
            profile["mean"] = float(series.mean()) if non_null > 0 else None
            profile["median"] = float(series.median()) if non_null > 0 else None
            profile["std"] = float(series.std()) if non_null > 1 else None
        elif series.dtype == "object":
            if non_null > 0:
                value_counts = series.value_counts().head(10)
                profile["top_values"] = {
                    str(k): int(v) for k, v in value_counts.items()
                }
                profile["avg_length"] = float(
                    series.dropna().astype(str).str.len().mean()
                )

        return profile

    def summary(self, profile: Dict[str, Any]) -> str:
        """Generate a human-readable profile summary."""
        s = profile.get("dataset_summary", {})
        c = profile.get("completeness_summary", {})
        r = profile.get("required_field_coverage", {})

        lines = [
            "=" * 60,
            "EHR DATASET PROFILE",
            "=" * 60,
            f"Facility Type: {s.get('facility_type', 'N/A').upper()}",
            f"Total Records: {s.get('total_records', 0):,}",
            f"Total Fields: {s.get('total_fields', 0)}",
            f"Profile Date: {s.get('profile_date', 'N/A')}",
            "",
            f"Overall Completeness: {c.get('overall_completeness_pct', 0):.1f}%",
            f"Required Field Coverage: {r.get('coverage_pct', 0):.1f}% "
            f"({r.get('present_count', 0)}/{r.get('required_count', 0)})",
        ]

        if r.get("missing_fields"):
            lines.append(f"\nMissing Required Fields:")
            for f in r["missing_fields"]:
                lines.append(f"  - {f}")

        lines.append("\nField Null Rates (top issues):")
        field_profiles = profile.get("field_profiles", {})
        sorted_fields = sorted(
            field_profiles.items(),
            key=lambda x: x[1].get("null_pct", 0),
            reverse=True
        )
        for field, fp in sorted_fields[:10]:
            null_pct = fp.get("null_pct", 0)
            if null_pct > 0:
                lines.append(f"  {field}: {null_pct:.1f}% null")

        lines.append("=" * 60)
        return "\n".join(lines)
