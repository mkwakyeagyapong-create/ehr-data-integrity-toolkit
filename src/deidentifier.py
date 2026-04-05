"""
Deidentifier — HIPAA-compliant de-identification for EHR datasets.

Removes or masks PHI fields in structured data (DataFrames) for safe
quality analysis and reporting.

Author: Michael Kwakye Agyapong
"""

import re
import hashlib
from typing import Dict, List, Optional


# Fields likely to contain PHI
PHI_FIELDS = {
    "patient_name", "first_name", "last_name", "name",
    "ssn", "social_security", "social_security_number",
    "address", "street", "street_address", "address_line",
    "phone", "phone_number", "telephone",
    "email", "email_address",
    "mrn", "medical_record_number",
    "account_number", "acct",
    "ip_address",
}

# Fields to hash rather than remove (preserves linkability)
HASH_FIELDS = {"patient_id", "encounter_id", "provider_npi"}

# Date fields to shift rather than remove
DATE_FIELDS = {"date_of_birth", "dob", "birth_date"}


class Deidentifier:
    """
    De-identifies structured EHR datasets by removing, hashing,
    or masking PHI fields.

    Parameters
    ----------
    config : dict
        Configuration with deidentification settings.
    """

    def __init__(self, config: dict):
        deid_config = config.get("deidentification", {})
        self.enabled = deid_config.get("enabled", True)

    def deidentify_dataframe(self, df):
        """
        De-identify a pandas DataFrame.

        Strategy:
        - Remove fields with names matching PHI patterns
        - Hash identifier fields (patient_id, encounter_id) to
          preserve linkability without exposing real IDs
        - Generalize dates of birth to year only

        Parameters
        ----------
        df : pandas.DataFrame
            Input dataset potentially containing PHI.

        Returns
        -------
        pandas.DataFrame
            De-identified dataset.
        """
        if not self.enabled:
            return df

        df_clean = df.copy()

        for col in df_clean.columns:
            col_lower = col.lower().strip()

            # Remove known PHI fields
            if col_lower in PHI_FIELDS:
                df_clean.drop(columns=[col], inplace=True)
                continue

            # Hash identifier fields
            if col_lower in HASH_FIELDS:
                df_clean[col] = df_clean[col].apply(
                    lambda x: self._hash_value(str(x)) if x is not None else None
                )
                continue

            # Generalize date of birth to year
            if col_lower in DATE_FIELDS:
                df_clean[col] = df_clean[col].apply(self._generalize_dob)
                continue

            # Check string fields for embedded PHI patterns
            if df_clean[col].dtype == "object":
                df_clean[col] = df_clean[col].apply(self._scrub_text_field)

        return df_clean

    def _hash_value(self, value: str) -> str:
        """One-way hash a value for de-identification."""
        salt = "ehr_integrity_toolkit_2025"
        return hashlib.sha256(f"{salt}{value}".encode()).hexdigest()[:16]

    def _generalize_dob(self, value) -> Optional[str]:
        """Generalize date of birth to year only."""
        if value is None:
            return None
        try:
            val_str = str(value)[:10]
            # Extract year only
            year = val_str[:4]
            if year.isdigit() and 1900 <= int(year) <= 2030:
                return f"{year}-01-01"
        except (ValueError, TypeError):
            pass
        return None

    def _scrub_text_field(self, value) -> Optional[str]:
        """Remove potential PHI patterns from text fields."""
        if value is None:
            return None
        text = str(value)
        # Remove SSN patterns
        text = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "[REDACTED]", text)
        # Remove phone patterns
        text = re.sub(r"\b\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b", "[REDACTED]", text)
        # Remove email patterns
        text = re.sub(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b",
                       "[REDACTED]", text)
        return text

    def get_phi_risk_assessment(self, df) -> Dict[str, str]:
        """Assess which fields may contain PHI."""
        risk = {}
        for col in df.columns:
            col_lower = col.lower().strip()
            if col_lower in PHI_FIELDS:
                risk[col] = "HIGH — matches known PHI field name"
            elif col_lower in HASH_FIELDS:
                risk[col] = "MEDIUM — identifier field (will be hashed)"
            elif col_lower in DATE_FIELDS:
                risk[col] = "MEDIUM — date of birth (will be generalized)"
            elif df[col].dtype == "object":
                # Sample check for PHI patterns
                sample = df[col].dropna().head(100).astype(str)
                has_ssn = sample.str.contains(r"\d{3}-\d{2}-\d{4}", regex=True).any()
                has_phone = sample.str.contains(r"\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", regex=True).any()
                if has_ssn or has_phone:
                    risk[col] = "HIGH — contains PHI patterns in values"
                else:
                    risk[col] = "LOW"
            else:
                risk[col] = "LOW"
        return risk
