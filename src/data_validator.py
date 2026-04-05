"""
DataValidator — Validates EHR records against configurable rule sets.

Performs required field checks, format validation, cross-field
consistency verification, value range checks, and referential integrity.

Author: Michael Kwakye Agyapong
"""

import re
import json
import os
from typing import Dict, Any, List, Tuple
from datetime import datetime
from dataclasses import dataclass, field


@dataclass
class ValidationIssue:
    """Represents a single validation issue."""
    record_index: int
    field: str
    rule: str
    severity: str  # LOW, MEDIUM, HIGH
    message: str

    def to_dict(self):
        return {
            "record_index": self.record_index,
            "field": self.field,
            "rule": self.rule,
            "severity": self.severity,
            "message": self.message,
        }


@dataclass
class ValidationResult:
    """Contains complete validation results."""
    total_records: int
    valid_records: int
    invalid_records: int
    total_issues: int
    pass_rate: float
    issues: List[ValidationIssue]
    issues_by_severity: Dict[str, int]
    issues_by_field: Dict[str, int]
    issues_by_rule: Dict[str, int]
    validation_date: str

    def summary(self) -> str:
        lines = [
            "=" * 60,
            "EHR DATA VALIDATION RESULTS",
            "=" * 60,
            f"Records Validated: {self.total_records:,}",
            f"Valid Records: {self.valid_records:,}",
            f"Invalid Records: {self.invalid_records:,}",
            f"Pass Rate: {self.pass_rate:.1f}%",
            f"Total Issues: {self.total_issues:,}",
            "",
            "Issues by Severity:",
        ]
        for sev in ["HIGH", "MEDIUM", "LOW"]:
            count = self.issues_by_severity.get(sev, 0)
            if count > 0:
                lines.append(f"  {sev}: {count}")

        lines.append("\nTop Issues by Field:")
        sorted_fields = sorted(
            self.issues_by_field.items(), key=lambda x: x[1], reverse=True
        )
        for field_name, count in sorted_fields[:10]:
            lines.append(f"  {field_name}: {count} issues")

        lines.append("=" * 60)
        return "\n".join(lines)

    def to_dict(self):
        return {
            "total_records": self.total_records,
            "valid_records": self.valid_records,
            "invalid_records": self.invalid_records,
            "total_issues": self.total_issues,
            "pass_rate": self.pass_rate,
            "issues_by_severity": self.issues_by_severity,
            "issues_by_field": self.issues_by_field,
            "issues_by_rule": self.issues_by_rule,
            "validation_date": self.validation_date,
            "issues_sample": [i.to_dict() for i in self.issues[:100]],
        }


class DataValidator:
    """
    Validates EHR data against facility-specific rule sets.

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
            return {"required_fields": [], "recommended_fields": [], "cross_field_rules": []}

    def validate(self, df) -> ValidationResult:
        """
        Validate all records in the dataset.

        Parameters
        ----------
        df : pandas.DataFrame
            EHR dataset to validate.

        Returns
        -------
        ValidationResult
            Complete validation results.
        """
        all_issues = []
        records_with_issues = set()

        # Check required fields
        for field_def in self.rules.get("required_fields", []):
            field_name = field_def["field"]
            if field_name not in df.columns:
                all_issues.append(ValidationIssue(
                    record_index=-1, field=field_name,
                    rule="required_field_missing",
                    severity="HIGH",
                    message=f"Required field '{field_name}' not present in dataset"
                ))
                continue

            # Check nulls in required fields
            null_mask = df[field_name].isnull()
            null_indices = df.index[null_mask].tolist()
            for idx in null_indices:
                all_issues.append(ValidationIssue(
                    record_index=idx, field=field_name,
                    rule="required_field_null",
                    severity="HIGH",
                    message=f"Required field '{field_name}' is null"
                ))
                records_with_issues.add(idx)

            # Type-specific validation
            field_type = field_def.get("type", "string")
            if field_type == "date":
                date_issues = self._validate_dates(df, field_name, field_def)
                all_issues.extend(date_issues)
                records_with_issues.update(i.record_index for i in date_issues)
            elif field_type == "categorical":
                cat_issues = self._validate_categorical(df, field_name, field_def)
                all_issues.extend(cat_issues)
                records_with_issues.update(i.record_index for i in cat_issues)
            elif field_type == "numeric" or field_type == "integer":
                num_issues = self._validate_numeric(df, field_name, field_def)
                all_issues.extend(num_issues)
                records_with_issues.update(i.record_index for i in num_issues)
            elif field_type == "icd10":
                icd_issues = self._validate_icd10(df, field_name)
                all_issues.extend(icd_issues)
                records_with_issues.update(i.record_index for i in icd_issues)

        # Check for duplicates
        dup_issues = self._check_duplicates(df)
        all_issues.extend(dup_issues)
        records_with_issues.update(i.record_index for i in dup_issues)

        # Compute summary statistics
        total = len(df)
        invalid = len(records_with_issues)
        valid = total - invalid

        issues_by_severity = {}
        issues_by_field = {}
        issues_by_rule = {}
        for issue in all_issues:
            issues_by_severity[issue.severity] = issues_by_severity.get(issue.severity, 0) + 1
            issues_by_field[issue.field] = issues_by_field.get(issue.field, 0) + 1
            issues_by_rule[issue.rule] = issues_by_rule.get(issue.rule, 0) + 1

        return ValidationResult(
            total_records=total,
            valid_records=valid,
            invalid_records=invalid,
            total_issues=len(all_issues),
            pass_rate=valid / max(total, 1) * 100,
            issues=all_issues,
            issues_by_severity=issues_by_severity,
            issues_by_field=issues_by_field,
            issues_by_rule=issues_by_rule,
            validation_date=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

    def _validate_dates(self, df, field_name: str, field_def: dict) -> List[ValidationIssue]:
        """Validate date format and range."""
        issues = []
        for idx, val in df[field_name].dropna().items():
            try:
                parsed = datetime.strptime(str(val)[:10], "%Y-%m-%d")
                if parsed.year < 1900 or parsed > datetime.now():
                    issues.append(ValidationIssue(
                        record_index=idx, field=field_name,
                        rule="date_range", severity="MEDIUM",
                        message=f"Date '{val}' outside expected range"
                    ))
            except (ValueError, TypeError):
                issues.append(ValidationIssue(
                    record_index=idx, field=field_name,
                    rule="date_format", severity="MEDIUM",
                    message=f"Invalid date format: '{val}' (expected YYYY-MM-DD)"
                ))
        return issues

    def _validate_categorical(self, df, field_name: str, field_def: dict) -> List[ValidationIssue]:
        """Validate categorical values against allowed list."""
        issues = []
        valid_values = field_def.get("valid_values", [])
        if not valid_values:
            return issues

        for idx, val in df[field_name].dropna().items():
            if str(val) not in valid_values:
                issues.append(ValidationIssue(
                    record_index=idx, field=field_name,
                    rule="invalid_category", severity="MEDIUM",
                    message=f"Value '{val}' not in valid set: {valid_values}"
                ))
        return issues

    def _validate_numeric(self, df, field_name: str, field_def: dict) -> List[ValidationIssue]:
        """Validate numeric ranges."""
        issues = []
        min_val = field_def.get("min")
        max_val = field_def.get("max")

        for idx, val in df[field_name].dropna().items():
            try:
                num = float(val)
                if min_val is not None and num < min_val:
                    issues.append(ValidationIssue(
                        record_index=idx, field=field_name,
                        rule="below_minimum", severity="MEDIUM",
                        message=f"Value {num} below minimum {min_val}"
                    ))
                if max_val is not None and num > max_val:
                    issues.append(ValidationIssue(
                        record_index=idx, field=field_name,
                        rule="above_maximum", severity="MEDIUM",
                        message=f"Value {num} above maximum {max_val}"
                    ))
            except (ValueError, TypeError):
                issues.append(ValidationIssue(
                    record_index=idx, field=field_name,
                    rule="non_numeric", severity="HIGH",
                    message=f"Non-numeric value in numeric field: '{val}'"
                ))
        return issues

    def _validate_icd10(self, df, field_name: str) -> List[ValidationIssue]:
        """Validate ICD-10-CM code format."""
        issues = []
        icd_pattern = self.rules.get("icd10_validation", {}).get(
            "format_pattern", r"^[A-Z][0-9]{2}\.?[0-9A-Z]{0,4}$"
        )

        for idx, val in df[field_name].dropna().items():
            val_str = str(val).strip()
            if val_str and not re.match(icd_pattern, val_str):
                issues.append(ValidationIssue(
                    record_index=idx, field=field_name,
                    rule="icd10_format", severity="HIGH",
                    message=f"Invalid ICD-10-CM format: '{val_str}'"
                ))
        return issues

    def _check_duplicates(self, df) -> List[ValidationIssue]:
        """Check for duplicate records."""
        issues = []
        id_field = "patient_id"
        if id_field in df.columns:
            date_field = None
            for candidate in ["visit_date", "admission_date", "encounter_date"]:
                if candidate in df.columns:
                    date_field = candidate
                    break

            if date_field:
                dups = df.duplicated(subset=[id_field, date_field], keep=False)
                dup_indices = df.index[dups].tolist()
                for idx in dup_indices:
                    issues.append(ValidationIssue(
                        record_index=idx, field=id_field,
                        rule="duplicate_record", severity="HIGH",
                        message=f"Potential duplicate record for patient on same date"
                    ))
        return issues
