"""
IntegrityMonitor — Tracks data quality metrics over time and detects
quality degradation trends.

Author: Michael Kwakye Agyapong
"""

import json
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional


class IntegrityMonitor:
    """
    Monitors EHR data quality trends over time.

    Stores quality scores from successive analyses and detects
    degradation patterns that may indicate systematic documentation
    or data entry problems.

    Parameters
    ----------
    config : dict
        Toolkit configuration with monitoring settings.
    """

    def __init__(self, config: dict):
        mon_config = config.get("monitoring", {})
        self.alert_threshold = mon_config.get("alert_threshold", 10)
        self.trend_window_days = mon_config.get("trend_window_days", 90)
        self.history_file = "reports/quality_history.json"
        self.history = self._load_history()

    def _load_history(self) -> List[Dict[str, Any]]:
        try:
            with open(self.history_file, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _save_history(self):
        os.makedirs(os.path.dirname(self.history_file) or ".", exist_ok=True)
        with open(self.history_file, "w") as f:
            json.dump(self.history, f, indent=2, default=str)

    def record_score(self, quality_report: Dict[str, Any]):
        """Record a quality score for trend tracking."""
        entry = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "composite_score": quality_report.get("composite_score", 0),
            "dimension_scores": quality_report.get("dimension_scores", {}),
            "total_records": quality_report.get("total_records", 0),
        }
        self.history.append(entry)
        self._save_history()

    def get_trend(self) -> Dict[str, Any]:
        """
        Analyze quality score trends.

        Returns
        -------
        dict
            Trend analysis with direction, magnitude, and alerts.
        """
        if len(self.history) < 2:
            return {
                "status": "insufficient_data",
                "message": "Need at least 2 data points for trend analysis.",
                "data_points": len(self.history),
            }

        # Filter to trend window
        cutoff = datetime.now() - timedelta(days=self.trend_window_days)
        recent = [
            h for h in self.history
            if datetime.strptime(h["date"], "%Y-%m-%d") >= cutoff
        ]

        if len(recent) < 2:
            recent = self.history[-10:]  # Use last 10 entries as fallback

        scores = [h["composite_score"] for h in recent]
        first_half = scores[:len(scores) // 2]
        second_half = scores[len(scores) // 2:]

        avg_first = sum(first_half) / len(first_half)
        avg_second = sum(second_half) / len(second_half)
        change = avg_second - avg_first

        # Determine trend direction
        if change > 2:
            direction = "improving"
        elif change < -2:
            direction = "declining"
        else:
            direction = "stable"

        # Generate alerts
        alerts = []
        if change < -self.alert_threshold:
            alerts.append({
                "type": "quality_decline",
                "severity": "HIGH",
                "message": (
                    f"Quality score declined by {abs(change):.1f} points. "
                    f"Previous average: {avg_first:.1f}, "
                    f"Current average: {avg_second:.1f}."
                ),
            })

        # Dimension-level trends
        dimension_trends = {}
        if recent[-1].get("dimension_scores") and recent[0].get("dimension_scores"):
            for dim in recent[-1]["dimension_scores"]:
                current = recent[-1]["dimension_scores"].get(dim, 0)
                previous = recent[0]["dimension_scores"].get(dim, 0)
                dim_change = current - previous
                dimension_trends[dim] = {
                    "current": current,
                    "previous": previous,
                    "change": round(dim_change, 1),
                    "direction": "improving" if dim_change > 2 else "declining" if dim_change < -2 else "stable",
                }

        return {
            "status": "analyzed",
            "direction": direction,
            "change_magnitude": round(change, 1),
            "current_score": scores[-1] if scores else 0,
            "data_points": len(recent),
            "window_days": self.trend_window_days,
            "alerts": alerts,
            "dimension_trends": dimension_trends,
            "score_history": [
                {"date": h["date"], "score": h["composite_score"]}
                for h in recent
            ],
        }
