# User Guide

## EHR Data Integrity Toolkit

### Getting Started

This toolkit helps healthcare facilities validate, score, and monitor the quality of their Electronic Health Record data. It is designed for staff with basic computer skills — no programming experience required for command-line usage.

### System Requirements

- Python 3.8 or higher
- 500 MB free disk space
- Any operating system (Windows, Mac, Linux)

### Installation

1. Download or clone the repository
2. Open a terminal/command prompt
3. Navigate to the toolkit directory
4. Run: `pip install -r requirements.txt`

### Preparing Your Data

The toolkit works with CSV (comma-separated values) files exported from your EHR system. Most EHR systems can export patient data to CSV format.

**Required steps:**
1. Export your patient/encounter data from your EHR as a CSV file
2. Ensure the CSV has a header row with column names
3. Place the file in a location you can access from the terminal

**Important:** The toolkit includes built-in de-identification. However, always follow your facility's HIPAA policies when handling patient data.

### Facility Types

The toolkit includes pre-configured profiles for three facility types:

| Type | Code | Description |
|------|------|-------------|
| Long-Term Care | `ltc` | Skilled nursing facilities, nursing homes |
| Community Health Center | `fqhc` | Federally Qualified Health Centers |
| Critical Access Hospital | `cah` | Rural hospitals (≤25 beds) |

Choose the profile that matches your facility when running the toolkit.

### Using the Command Line

#### Profile Your Data

See what's in your dataset — field counts, null rates, value distributions:

```bash
python -m src.cli profile --input your_data.csv --facility-type ltc
```

#### Validate Data Integrity

Check your data for missing fields, format errors, and inconsistencies:

```bash
python -m src.cli validate --input your_data.csv --facility-type fqhc
```

#### Generate Quality Report

Get a comprehensive quality score with an HTML dashboard:

```bash
python -m src.cli report --input your_data.csv --facility-type ltc --format html --output reports/
```

Then open `reports/dashboard.html` in your web browser.

#### Check Compliance

Verify data meets reporting standard requirements:

```bash
python -m src.cli compliance --input your_data.csv --standard uds
```

Available standards: `uds` (FQHC), `qpp` (CAH), `cms_quality_measures` (LTC)

#### Full Analysis

Run the complete pipeline in one command:

```bash
python -m src.cli full --input your_data.csv --facility-type cah --output reports/
```

### Using Python Scripts

For more control, use the toolkit in Python:

```python
from src.toolkit import EHRIntegrityToolkit

# Initialize for your facility type
toolkit = EHRIntegrityToolkit(facility_type="ltc")

# Profile
profile = toolkit.profile_dataset("your_data.csv")

# Validate
results = toolkit.validate("your_data.csv")
print(results.summary())

# Score quality
quality = toolkit.score_quality("your_data.csv")
print(f"Score: {quality['composite_score']}/100")

# Generate dashboard
toolkit.generate_dashboard(quality, "reports/dashboard.html")
```

### Understanding Quality Scores

The toolkit scores data quality across six dimensions:

| Dimension | What It Measures | Weight |
|-----------|-----------------|--------|
| **Completeness** | Are required fields populated? | 25% |
| **Accuracy** | Do values match expected formats and ranges? | 20% |
| **Consistency** | Are cross-field values logically consistent? | 20% |
| **Timeliness** | Are records entered within expected timeframes? | 15% |
| **Validity** | Are values from valid code sets (ICD-10, etc.)? | 10% |
| **Uniqueness** | Are there unintended duplicate records? | 10% |

**Score interpretation:**
- 90-100: Excellent data quality
- 80-89: Good — minor issues to address
- 60-79: Fair — significant improvement needed
- Below 60: Poor — urgent attention required

### Understanding Severity Levels

Issues are classified by severity:

- **HIGH** — Missing required fields, invalid codes, data integrity violations that affect billing, quality reporting, or patient safety
- **MEDIUM** — Format inconsistencies, partial documentation, deviations from best practice that should be corrected
- **LOW** — Minor issues, recommendations for improvement, non-critical documentation gaps

### De-identification

The toolkit includes automatic PHI protection:

- **Removed:** Patient names, SSNs, addresses, phone numbers, emails
- **Hashed:** Patient IDs, encounter IDs (preserves linkability without exposing real values)
- **Generalized:** Dates of birth (converted to year only)

To de-identify a dataset before sharing:

```python
toolkit.deidentify_dataset("input.csv", "deidentified_output.csv")
```

### Customizing Validation Rules

Edit the JSON files in `config/` to customize validation rules for your facility:

- `validation_rules_ltc.json` — Long-term care rules
- `validation_rules_fqhc.json` — Community health center rules
- `validation_rules_cah.json` — Critical access hospital rules

You can add, remove, or modify required fields, valid value sets, cross-field rules, and compliance reporting fields.

### Monitoring Quality Over Time

The toolkit can track quality trends across successive analyses:

```python
from src.integrity_monitor import IntegrityMonitor

monitor = IntegrityMonitor(config)
monitor.record_score(quality_report)

trend = monitor.get_trend()
print(f"Trend: {trend['direction']} ({trend['change_magnitude']:+.1f} points)")
```

Quality history is stored in `reports/quality_history.json` and can be reviewed to identify trends, seasonal patterns, or the impact of process improvements.

### Troubleshooting

**"Config not found" warning:** The toolkit will use default settings. To fix, ensure `config/settings.yaml` is in the correct location relative to your working directory.

**CSV encoding errors:** If your EHR exports use non-UTF-8 encoding, convert the file first: `python -c "import pandas as pd; pd.read_csv('input.csv', encoding='latin-1').to_csv('output.csv', index=False)"`

**Memory issues with large datasets:** For files with more than 100,000 records, process in batches by splitting the CSV file.

### Support and Contributing

This toolkit is open-source and free to use. If you encounter issues or have suggestions:

1. Check the [GitHub Issues](https://github.com/mkagyapong/ehr-data-integrity-toolkit/issues) page
2. Submit a bug report or feature request
3. Facilities interested in piloting the toolkit are encouraged to contact the author

### Author

**Michael Kwakye Agyapong**
Healthcare Data Analytics | Clinical Informatics | EHR Data Integrity
Tiffin University, Tiffin, Ohio
Email: mkwakyeagyapong@gmail.com
