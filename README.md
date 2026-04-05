# EHR Data Integrity Toolkit

An open-access toolkit of Python utilities for Electronic Health Record (EHR) data validation, quality scoring, and integrity monitoring — designed for deployment in resource-constrained healthcare settings including long-term care facilities, community health centers, and Critical Access Hospitals.

## Overview

Over 77 million Americans receive care at long-term care facilities, Federally Qualified Health Centers (FQHCs), and Critical Access Hospitals (CAHs) — institutions that systematically lack the advanced clinical informatics infrastructure needed to ensure accurate, complete, and regulatory-compliant health records. This toolkit provides practical, deployable tools that these facilities can use immediately to monitor and improve the integrity of their EHR data without requiring commercial software licenses, dedicated informatics staff, or specialized technical expertise.

The toolkit addresses the full spectrum of EHR data integrity challenges:

- **Data validation** — Verify completeness, consistency, and format compliance of EHR data exports
- **Quality scoring** — Generate standardized quality metrics for clinical documentation
- **Integrity monitoring** — Track data quality trends over time with automated dashboards
- **Compliance checking** — Validate documentation against CMS reporting requirements
- **Data profiling** — Understand the structure, content, and completeness of EHR datasets
- **Export preparation** — Clean and standardize data for quality reporting submissions (UDS, QPP, HEDIS)

## Key Features

- **Zero licensing cost** — Built entirely on open-source Python libraries
- **No database required** — Works with CSV, JSON, and flat-file EHR exports
- **GUI-friendly** — Command-line interface with clear prompts for non-technical users
- **Facility-type specific** — Pre-configured profiles for LTC, FQHC, and CAH settings
- **Report-ready** — Generates HTML dashboards and CSV summaries for quality committees
- **Modular** — Use individual tools or the full pipeline based on your needs
- **HIPAA-aware** — Built-in de-identification utilities for safe data handling

## Installation

```bash
git clone https://github.com/mkagyapong/ehr-data-integrity-toolkit.git
cd ehr-data-integrity-toolkit
pip install -r requirements.txt
```

## Quick Start

```python
from src.toolkit import EHRIntegrityToolkit

# Initialize with facility-type profile
toolkit = EHRIntegrityToolkit(facility_type="ltc")

# Profile a dataset
profile = toolkit.profile_dataset("patient_records.csv")
print(profile.summary())

# Validate data integrity
results = toolkit.validate("patient_records.csv")
print(f"Records Validated: {results.total_records}")
print(f"Pass Rate: {results.pass_rate:.1f}%")
print(f"Issues Found: {results.total_issues}")

# Generate quality dashboard
toolkit.generate_dashboard(results, output="reports/quality_dashboard.html")
```

## Command-Line Interface

```bash
# Profile a dataset
python -m src.cli profile --input data/patients.csv --facility-type ltc

# Validate data integrity
python -m src.cli validate --input data/patients.csv --facility-type fqhc --output reports/

# Generate quality report
python -m src.cli report --input data/patients.csv --format html --output reports/

# Run compliance check
python -m src.cli compliance --input data/patients.csv --standard uds --output reports/
```

## Modules

### 1. Data Profiler (`src/data_profiler.py`)
Analyzes EHR dataset structure, completeness, and statistical properties. Generates field-level summaries including null rates, value distributions, and format compliance.

### 2. Data Validator (`src/data_validator.py`)
Validates EHR records against configurable rule sets including required field checks, format validation, cross-field consistency, value range verification, and referential integrity.

### 3. Quality Scorer (`src/quality_scorer.py`)
Computes standardized data quality scores across six dimensions: completeness, accuracy, consistency, timeliness, validity, and uniqueness.

### 4. Compliance Checker (`src/compliance_checker.py`)
Validates data against healthcare reporting standards including CMS Uniform Data System (UDS), Quality Payment Program (QPP), and HEDIS measure requirements.

### 5. Integrity Monitor (`src/integrity_monitor.py`)
Tracks data quality metrics over time, detects quality degradation trends, and generates alerts when metrics fall below configurable thresholds.

### 6. De-identifier (`src/deidentifier.py`)
HIPAA Safe Harbor-compliant PHI removal for safe data handling during quality analysis.

### 7. Report Generator (`src/report_generator.py`)
Produces HTML dashboards, CSV summaries, and JSON reports for quality committees and compliance reviews.

## Facility-Type Profiles

The toolkit includes pre-configured validation profiles tailored to three facility types:

### Long-Term Care (LTC)
- MDS assessment completeness validation
- Care plan documentation requirements
- CMS quality measure data elements
- Medicare Part A/B billing data fields

### Federally Qualified Health Centers (FQHC)
- UDS reporting field requirements
- Section 330 compliance data elements
- Sliding fee scale documentation
- Enabling services tracking

### Critical Access Hospitals (CAH)
- Condition of Participation data elements
- Cost report data validation
- 96-hour average length of stay monitoring
- Quality reporting program data fields

## Example Output

```
================================================================
EHR DATA INTEGRITY REPORT
================================================================
Facility Type: Long-Term Care
Dataset: patient_records.csv
Records Analyzed: 1,247
Date: 2025-03-15

OVERALL DATA QUALITY SCORE: 73/100

DIMENSION SCORES:
  Completeness:  68/100  ▓▓▓▓▓▓▓░░░
  Accuracy:      82/100  ▓▓▓▓▓▓▓▓░░
  Consistency:   71/100  ▓▓▓▓▓▓▓░░░
  Timeliness:    85/100  ▓▓▓▓▓▓▓▓▓░
  Validity:      77/100  ▓▓▓▓▓▓▓▓░░
  Uniqueness:    95/100  ▓▓▓▓▓▓▓▓▓▓

TOP ISSUES:
  [HIGH] 312 records missing diagnosis codes (25.0%)
  [HIGH] 189 records with incomplete medication lists (15.2%)
  [MED]  156 records with date format inconsistencies (12.5%)
  [MED]  98 records with missing provider signatures (7.9%)
  [LOW]  67 records with non-standard abbreviations (5.4%)

TREND: Quality score decreased 4 points from last month.
       Completeness dimension driving decline.

RECOMMENDED ACTIONS:
  1. Address diagnosis code documentation gaps
  2. Standardize medication list entry procedures
  3. Implement date format validation at point of entry
================================================================
```

## Project Structure

```
ehr-data-integrity-toolkit/
├── README.md
├── LICENSE
├── requirements.txt
├── setup.py
├── .gitignore
├── config/
│   ├── settings.yaml
│   ├── validation_rules_ltc.json
│   ├── validation_rules_fqhc.json
│   └── validation_rules_cah.json
├── src/
│   ├── __init__.py
│   ├── toolkit.py
│   ├── data_profiler.py
│   ├── data_validator.py
│   ├── quality_scorer.py
│   ├── compliance_checker.py
│   ├── integrity_monitor.py
│   ├── deidentifier.py
│   ├── report_generator.py
│   └── cli.py
├── templates/
│   └── dashboard.html
├── tests/
│   ├── __init__.py
│   └── test_toolkit.py
├── examples/
│   ├── validate_ltc_data.py
│   └── sample_data.csv
└── docs/
    └── USER_GUIDE.md
```

## Research Context

This project is part of an applied research program developing open-access informatics tools for underserved U.S. healthcare facilities. Related publications:

1. Agyapong, M. K. "Bridging the Clinical Informatics Gap: Evaluating Open-Access NLP Solutions for EHR Data Integrity in Critical Access Hospitals and Federally Qualified Health Centers." (2025).

2. Agyapong, M. K. "Impact of Natural Language Processing on Clinical Documentation Quality: Evidence from the United States of America." *ResearchGate* (Under Review).

## Contributing

Contributions are welcome. Please submit issues and pull requests on GitHub. Facilities interested in piloting the toolkit are encouraged to reach out to the author.

## License

MIT License — See [LICENSE](LICENSE) for details.

## Author

**Michael Kwakye Agyapong**
Healthcare Data Analytics | Clinical Informatics | EHR Data Integrity
Tiffin University, Tiffin, Ohio
Email: mkwakyeagyapong@gmail.com

## Citation

```bibtex
@software{agyapong2025ehrtoolkit,
  author = {Agyapong, Michael Kwakye},
  title = {EHR Data Integrity Toolkit},
  year = {2025},
  url = {https://github.com/mkagyapong/ehr-data-integrity-toolkit}
}
```
