"""
Example: Validate EHR data from a long-term care facility.

Demonstrates the full EHR Data Integrity Toolkit pipeline:
profiling, validation, quality scoring, compliance checking,
and dashboard generation.

Author: Michael Kwakye Agyapong
"""

import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.toolkit import EHRIntegrityToolkit


def main():
    print("=" * 60)
    print("EHR DATA INTEGRITY TOOLKIT — LTC FACILITY DEMO")
    print("=" * 60)
    print()

    # Initialize toolkit for Long-Term Care facility
    toolkit = EHRIntegrityToolkit(facility_type="ltc")

    # Use sample data
    sample_file = os.path.join(os.path.dirname(__file__), "sample_data.csv")
    if not os.path.exists(sample_file):
        print(f"Sample data not found at {sample_file}")
        print("Please ensure sample_data.csv is in the examples/ directory.")
        return

    # Step 1: Profile the dataset
    print("STEP 1: Dataset Profiling")
    print("-" * 40)
    profile = toolkit.profile_dataset(sample_file)
    print(toolkit.profiler.summary(profile))
    print()

    # Step 2: Validate data integrity
    print("STEP 2: Data Validation")
    print("-" * 40)
    validation = toolkit.validate(sample_file)
    print(validation.summary())
    print()

    # Step 3: Score data quality
    print("STEP 3: Quality Scoring")
    print("-" * 40)
    quality = toolkit.score_quality(sample_file)
    print(f"Composite Quality Score: {quality['composite_score']:.1f}/100")
    print("\nDimension Scores:")
    for dim, score in quality["dimension_scores"].items():
        bar = "▓" * int(score / 10) + "░" * (10 - int(score / 10))
        print(f"  {dim:15s}: {score:5.1f}/100  {bar}")
    print()

    # Step 4: Compliance check
    print("STEP 4: Compliance Check (CMS Quality Measures)")
    print("-" * 40)
    compliance = toolkit.check_compliance(sample_file)
    print(f"Standard: {compliance['standard'].upper()}")
    print(f"Compliance Score: {compliance['compliance_score']:.1f}%")
    if compliance.get("missing_required_fields"):
        print(f"Missing Fields: {', '.join(compliance['missing_required_fields'])}")
    if compliance.get("recommendations"):
        print("\nTop Recommendations:")
        for i, rec in enumerate(compliance["recommendations"][:5], 1):
            print(f"  {i}. {rec}")
    print()

    # Step 5: Generate reports
    print("STEP 5: Generating Reports")
    print("-" * 40)
    os.makedirs("output/ltc_reports", exist_ok=True)

    # JSON report
    results = {
        "profile": profile,
        "validation": validation.to_dict(),
        "quality": quality,
        "compliance": compliance,
    }
    toolkit.reporter.generate_json_report(results, "output/ltc_reports/full_report.json")
    print("  JSON report: output/ltc_reports/full_report.json")

    # HTML dashboard
    toolkit.generate_dashboard(results, "output/ltc_reports/dashboard.html")
    print("  HTML dashboard: output/ltc_reports/dashboard.html")

    # PHI risk assessment
    print("\nSTEP 6: PHI Risk Assessment")
    print("-" * 40)
    import pandas as pd
    df = pd.read_csv(sample_file)
    phi_risk = toolkit.deidentifier.get_phi_risk_assessment(df)
    for field, risk in phi_risk.items():
        if "HIGH" in risk or "MEDIUM" in risk:
            print(f"  {field}: {risk}")

    print("\n" + "=" * 60)
    print("ANALYSIS COMPLETE")
    print(f"Quality Score: {quality['composite_score']:.1f}/100")
    target = 85
    if quality["composite_score"] >= target:
        print(f"Status: MEETS target threshold ({target})")
    else:
        gap = target - quality["composite_score"]
        print(f"Status: BELOW target by {gap:.1f} points ({target})")
    print("=" * 60)


if __name__ == "__main__":
    main()
