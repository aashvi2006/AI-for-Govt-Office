"""Typed, document-specific extraction contracts. Values remain unverified claims."""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional

class ExtractedValue(BaseModel):
    model_config = ConfigDict(extra='forbid')
    value: Optional[str] = None
    evidence: Optional[str] = None
    confidence: Optional[float] = Field(default=None, ge=0, le=1)

class ExtractionPayload(BaseModel):
    model_config = ConfigDict(extra='forbid')
    fields: dict[str, ExtractedValue] = Field(default_factory=dict)
    notes: Optional[str] = None

DOCUMENT_FIELDS = {
    'identity': ['full_name', 'date_of_birth', 'gender', 'document_number', 'address'],
    'aadhaar': ['full_name', 'date_of_birth', 'gender', 'aadhaar_number', 'address'],
    'pan': ['full_name', 'pan_number', 'date_of_birth'],
    'income': [
        'full_name',
        'income_amount',
        'income_period',
        'document_number',
        'issuer',
        'issue_date'
    ],
    'residence': ['full_name', 'address', 'issue_date', 'issuer'],
    'caste': ['full_name', 'category', 'document_number', 'issuer', 'issue_date'],
    'education': ['full_name', 'institution', 'qualification', 'document_number', 'issue_date'],
    'bank': ['account_holder', 'account_number', 'ifsc', 'bank_name'],
    'default': ['full_name', 'document_number', 'date_of_birth', 'address', 'issue_date', 'issuer'],
}

def expected_fields(document_type: str):
    key = (document_type or '').lower()
    if key == 'marksheet':
        key = 'education'
    if key == 'address':
        key = 'residence'
    for group, fields in DOCUMENT_FIELDS.items():
        if group != 'default' and group in key:
            return fields
    return DOCUMENT_FIELDS['default']
