"""
ReportGenerator — Produces HTML dashboards, JSON reports, and CSV
summaries for EHR data integrity analysis.

Author: Michael Kwakye Agyapong
"""

import json
import os
from datetime import datetime
from typing import Dict, Any


class ReportGenerator:
    """Generates reports from toolkit analysis results."""

    def __init__(self, config: dict):
        self.config = config

    def generate_json_report(self, results: Dict[str, Any], output_path: str) -> str:
        """Export results to JSON."""
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

        # Convert non-serializable objects
        def serialize(obj):
            if hasattr(obj, "to_dict"):
                return obj.to_dict()
            if hasattr(obj, "__dict__"):
                return obj.__dict__
            return str(obj)

        with open(output_path, "w") as f:
            json.dump(results, f, indent=2, default=serialize)
        return output_path

    def generate_html_dashboard(self, results: Any, output_path: str) -> str:
        """Generate an HTML quality dashboard."""
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

        # Extract data depending on result type
        if isinstance(results, dict):
            quality = results.get("quality", {})
            validation = results.get("validation", {})
            profile = results.get("profile", {})
        else:
            quality = getattr(results, "to_dict", lambda: {})()
            validation = {}
            profile = {}

        composite = quality.get("composite_score", 0) if isinstance(quality, dict) else 0
        dimensions = quality.get("dimension_scores", {}) if isinstance(quality, dict) else {}

        # Build dimension bars
        dim_html = ""
        for dim, score in dimensions.items():
            color = "#27ae60" if score >= 80 else "#f39c12" if score >= 60 else "#e74c3c"
            dim_html += f"""
            <div style="margin:8px 0;">
                <div style="display:flex;justify-content:space-between;margin-bottom:2px;">
                    <span>{dim.replace('_', ' ').title()}</span>
                    <span style="font-weight:bold;">{score:.0f}/100</span>
                </div>
                <div style="background:#eee;border-radius:4px;overflow:hidden;height:20px;">
                    <div style="width:{score}%;background:{color};height:100%;
                         border-radius:4px;transition:width 0.5s;"></div>
                </div>
            </div>"""

        # Validation summary
        val_summary = ""
        if isinstance(validation, dict) and "issues_by_field" in validation:
            val_summary = "<h3>Top Data Quality Issues</h3><table><tr><th>Field</th><th>Issues</th></tr>"
            sorted_issues = sorted(
                validation.get("issues_by_field", {}).items(),
                key=lambda x: x[1], reverse=True
            )[:10]
            for field, count in sorted_issues:
                val_summary += f"<tr><td>{field}</td><td>{count}</td></tr>"
            val_summary += "</table>"
        elif hasattr(validation, "issues_by_field"):
            val_summary = "<h3>Top Data Quality Issues</h3><table><tr><th>Field</th><th>Issues</th></tr>"
            sorted_issues = sorted(
                validation.issues_by_field.items(),
                key=lambda x: x[1], reverse=True
            )[:10]
            for field, count in sorted_issues:
                val_summary += f"<tr><td>{field}</td><td>{count}</td></tr>"
            val_summary += "</table>"

        score_color = "#27ae60" if composite >= 80 else "#f39c12" if composite >= 60 else "#e74c3c"

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>EHR Data Integrity Dashboard</title>
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 900px;
               margin: 0 auto; padding: 20px; color: #333; background: #f9f9f9; }}
        .card {{ background: white; border-radius: 8px; padding: 24px;
                margin: 16px 0; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 12px; }}
        h2 {{ color: #2c3e50; margin-top: 0; }}
        h3 {{ color: #34495e; }}
        .score-badge {{ font-size: 64px; font-weight: bold; color: {score_color};
                       text-align: center; padding: 20px; }}
        .meta {{ color: #666; font-size: 13px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 12px 0; }}
        th, td {{ padding: 8px 12px; text-align: left; border-bottom: 1px solid #eee; }}
        th {{ background: #f8f9fa; font-weight: 600; }}
        .footer {{ margin-top: 40px; padding-top: 16px; border-top: 1px solid #ddd;
                  font-size: 11px; color: #999; text-align: center; }}
    </style>
</head>
<body>
    <h1>EHR Data Integrity Dashboard</h1>
    <p class="meta">Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>

    <div class="card">
        <h2>Overall Quality Score</h2>
        <div class="score-badge">{composite:.0f}/100</div>
        <p style="text-align:center;color:#666;">Composite Data Quality Score</p>
    </div>

    <div class="card">
        <h2>Quality Dimensions</h2>
        {dim_html}
    </div>

    <div class="card">
        {val_summary}
    </div>

    <div class="footer">
        Generated by EHR Data Integrity Toolkit v0.1.0<br>
        Author: Michael Kwakye Agyapong |
        <a href="https://github.com/mkagyapong/ehr-data-integrity-toolkit">GitHub</a>
    </div>
</body>
</html>"""

        with open(output_path, "w") as f:
            f.write(html)
        return output_path
