"""
Command-line interface for the EHR Data Integrity Toolkit.

Usage:
    python -m src.cli profile --input data.csv --facility-type ltc
    python -m src.cli validate --input data.csv --facility-type fqhc
    python -m src.cli report --input data.csv --format html --output reports/
    python -m src.cli compliance --input data.csv --standard uds

Author: Michael Kwakye Agyapong
"""

import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from src.toolkit import EHRIntegrityToolkit


def main():
    parser = argparse.ArgumentParser(
        description="EHR Data Integrity Toolkit — Validate, score, and monitor EHR data quality",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.cli profile --input patients.csv --facility-type ltc
  python -m src.cli validate --input patients.csv --facility-type fqhc
  python -m src.cli report --input patients.csv --format html --output reports/
  python -m src.cli compliance --input patients.csv --standard uds
  python -m src.cli full --input patients.csv --facility-type cah --output reports/
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Profile command
    profile_parser = subparsers.add_parser("profile", help="Profile an EHR dataset")
    profile_parser.add_argument("--input", "-i", required=True, help="Input CSV/JSON file")
    profile_parser.add_argument("--facility-type", "-f", default="ltc",
                                choices=["ltc", "fqhc", "cah"])

    # Validate command
    validate_parser = subparsers.add_parser("validate", help="Validate data integrity")
    validate_parser.add_argument("--input", "-i", required=True, help="Input CSV/JSON file")
    validate_parser.add_argument("--facility-type", "-f", default="ltc",
                                  choices=["ltc", "fqhc", "cah"])
    validate_parser.add_argument("--output", "-o", default="reports/", help="Output directory")

    # Report command
    report_parser = subparsers.add_parser("report", help="Generate quality report")
    report_parser.add_argument("--input", "-i", required=True, help="Input CSV/JSON file")
    report_parser.add_argument("--facility-type", "-f", default="ltc",
                                choices=["ltc", "fqhc", "cah"])
    report_parser.add_argument("--format", default="html", choices=["html", "json", "csv"])
    report_parser.add_argument("--output", "-o", default="reports/", help="Output directory")

    # Compliance command
    compliance_parser = subparsers.add_parser("compliance", help="Check reporting compliance")
    compliance_parser.add_argument("--input", "-i", required=True, help="Input CSV/JSON file")
    compliance_parser.add_argument("--facility-type", "-f", default="fqhc",
                                    choices=["ltc", "fqhc", "cah"])
    compliance_parser.add_argument("--standard", "-s", default="auto",
                                    choices=["auto", "uds", "qpp", "hedis"])
    compliance_parser.add_argument("--output", "-o", default="reports/", help="Output directory")

    # Full analysis command
    full_parser = subparsers.add_parser("full", help="Run complete analysis pipeline")
    full_parser.add_argument("--input", "-i", required=True, help="Input CSV/JSON file")
    full_parser.add_argument("--facility-type", "-f", default="ltc",
                              choices=["ltc", "fqhc", "cah"])
    full_parser.add_argument("--output", "-o", default="reports/", help="Output directory")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Initialize toolkit
    toolkit = EHRIntegrityToolkit(facility_type=args.facility_type)

    if args.command == "profile":
        profile = toolkit.profile_dataset(args.input)
        print(toolkit.profiler.summary(profile))

    elif args.command == "validate":
        results = toolkit.validate(args.input)
        print(results.summary())

    elif args.command == "report":
        os.makedirs(args.output, exist_ok=True)
        results = toolkit.full_analysis(args.input, args.output)
        if args.format == "html":
            path = toolkit.generate_dashboard(
                results, os.path.join(args.output, "dashboard.html")
            )
            print(f"Dashboard generated: {path}")

    elif args.command == "compliance":
        results = toolkit.check_compliance(args.input, args.standard)
        print(f"\nCompliance Check: {results['standard'].upper()}")
        print(f"Score: {results['compliance_score']:.1f}%")
        if results.get("missing_required_fields"):
            print(f"Missing Fields: {', '.join(results['missing_required_fields'])}")
        if results.get("recommendations"):
            print("\nRecommendations:")
            for r in results["recommendations"][:5]:
                print(f"  - {r}")

    elif args.command == "full":
        toolkit.full_analysis(args.input, args.output)


if __name__ == "__main__":
    main()
