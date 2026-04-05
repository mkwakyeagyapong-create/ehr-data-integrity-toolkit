"""
QualityScorer — Computes standardized data quality scores across
six dimensions: completeness, accuracy, consistency, timeliness,
validity, and uniqueness.

Author: Michael Kwakye Agyapong
"""

from typing import Dict, Any
from datetime import datetime


class QualityScorer:
    """
    Computes data quality scores across six standard dimensions.

    Parameters
    ----------
    config : dict
        Toolkit configuration with dimension weights.
    """

    def __init__(self, config: dict):
        dims = config.get("quality_dimensions", {})
        self.weights = {
            dim: info.get("weight", 1.0 / 6)
            for dim, info in dims.items()
        }

    def score(self, df, validation_result, profile) -> Dict[str, Any]:
        """
        Compute quality scores from validation results and profile data.

        Parameters
        ----------
        df : pandas.DataFrame
            The dataset.
        validation_result : ValidationResult
            Results from DataValidator.
        profile : dict
            Results from DataProfiler.

        Returns
        -------
        dict
            Quality scores with dimension breakdown.
        """
        dimensions = {}

        # Completeness — proportion of non-null required fields
        completeness_pct = profile.get("completeness_summary", {}).get(
            "overall_completeness_pct", 0
        )
        dimensions["completeness"] = min(100, completeness_pct)

        # Accuracy — proportion of records passing format/range checks
        accuracy_issues = sum(
            1 for i in validation_result.issues
            if i.rule in ("date_format", "non_numeric", "icd10_format",
                          "below_minimum", "above_maximum")
        )
        total_checks = max(validation_result.total_records * len(df.columns), 1)
        dimensions["accuracy"] = max(0, 100 - (accuracy_issues / total_checks * 100 * 10))

        # Consistency — proportion without cross-field conflicts
        consistency_issues = sum(
            1 for i in validation_result.issues
            if i.rule in ("invalid_category", "date_range")
        )
        dimensions["consistency"] = max(
            0, 100 - (consistency_issues / max(validation_result.total_records, 1) * 100)
        )

        # Timeliness — based on data recency
        dimensions["timeliness"] = self._score_timeliness(df)

        # Validity — proportion of values in valid code sets
        validity_issues = sum(
            1 for i in validation_result.issues
            if i.rule in ("icd10_format", "invalid_category")
        )
        dimensions["validity"] = max(
            0, 100 - (validity_issues / max(validation_result.total_records, 1) * 100)
        )

        # Uniqueness — inverse of duplicate rate
        dup_issues = sum(
            1 for i in validation_result.issues if i.rule == "duplicate_record"
        )
        dimensions["uniqueness"] = max(
            0, 100 - (dup_issues / max(validation_result.total_records, 1) * 100)
        )

        # Composite weighted score
        composite = sum(
            dimensions.get(dim, 0) * weight
            for dim, weight in self.weights.items()
        )

        return {
            "composite_score": round(composite, 1),
            "dimension_scores": {k: round(v, 1) for k, v in dimensions.items()},
            "weights": self.weights,
            "scoring_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_records": validation_result.total_records,
        }

    def _score_timeliness(self, df) -> float:
        """Score data timeliness based on most recent dates."""
        date_cols = []
        for col in df.columns:
            if "date" in col.lower():
                date_cols.append(col)

        if not date_cols:
            return 75.0  # Default if no date columns

        try:
            import pandas as pd
            most_recent = None
            for col in date_cols:
                dates = pd.to_datetime(df[col], errors="coerce").dropna()
                if len(dates) > 0:
                    col_max = dates.max()
                    if most_recent is None or col_max > most_recent:
                        most_recent = col_max

            if most_recent is not None:
                days_old = (datetime.now() - most_recent.to_pydatetime()).days
                if days_old <= 7:
                    return 100.0
                elif days_old <= 30:
                    return 90.0
                elif days_old <= 90:
                    return 75.0
                elif days_old <= 180:
                    return 60.0
                else:
                    return 40.0
        except Exception:
            pass

        return 75.0
