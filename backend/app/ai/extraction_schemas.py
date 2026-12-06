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
        'monthly_income',
        'income_period',
        'document_number',
        'issuer',
        'issue_date'
    ],
    'residence': ['full_name', 'address', 'issue_date', 'issuer'],
    'caste': ['full_name', 'category', 'document_number', 'issuer', 'issue_date'],
    'education': ['full_name', 'institution', 'qualification', 'document_number', 'issue_date', 'roll_number', 'exam_year', 'total_marks', 'maximum_marks', 'percentage', 'grade', 'result'],
    'bank': ['account_holder', 'account_number', 'ifsc', 'bank_name'],
    'passport': ['full_name', 'document_number', 'date_of_birth', 'nationality', 'issue_date', 'expiry_date', 'issuer'],
    'driving_licence': ['full_name', 'document_number', 'date_of_birth', 'address', 'issue_date', 'expiry_date', 'vehicle_class', 'issuer'],
    'birth': ['full_name', 'date_of_birth', 'place_of_birth', 'father_name', 'mother_name', 'document_number', 'issue_date', 'issuer'],
    'ration': ['full_name', 'document_number', 'address', 'category', 'issue_date'],
    'voter': ['full_name', 'document_number', 'date_of_birth', 'address'],
    'disability': ['full_name', 'document_number', 'issue_date', 'expiry_date', 'issuer'],
    'utility': ['full_name', 'address', 'document_number', 'billing_period', 'amount_due', 'issue_date'],
    'employment': ['full_name', 'employer', 'designation', 'income_amount', 'income_period', 'issue_date'],
    'default': ['full_name', 'document_number', 'date_of_birth', 'address', 'issue_date', 'issuer', 'expiry_date', 'institution', 'qualification', 'income_amount', 'income_period'],
}

def expected_fields(document_type: str):
    key = (document_type or '').lower()
    if key in ('marksheet', 'academic', 'academic_marksheet'):
        key = 'education'
    if key in ('address', 'address_proof'):
        key = 'residence'
    for group, fields in DOCUMENT_FIELDS.items():
        if group != 'default' and group in key:
            return fields
    return DOCUMENT_FIELDS['default']

CLASSIFICATION_FIELDS = ['full_name', 'date_of_birth', 'gender', 'income_amount', 'monthly_income', 'institution', 'address']
