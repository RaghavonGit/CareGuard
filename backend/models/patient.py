from typing import Optional, List
from pydantic import BaseModel, Field


class PatientInput(BaseModel):
    name: str = Field(..., min_length=1, description="Patient full name")
    prior_admissions: int = Field(..., ge=0, description="Number of prior inpatient visits")
    diagnosis_code: str = Field(..., description="Primary ICD-10 diagnosis code")
    length_of_stay: int = Field(..., ge=0, description="Days in hospital")
    age: int = Field(..., ge=0, le=120, description="Patient age in years")
    hba1c: float = Field(..., ge=0.0, description="HbA1c lab value")
    medication_count: int = Field(..., ge=0, description="Number of medications at discharge")
    num_diagnoses: int = Field(default=3, ge=0, description="Number of concurrent diagnoses")
    num_procedures: int = Field(default=1, ge=0, description="Number of procedures performed")
    insulin_flag: int = Field(default=0, ge=0, le=1, description="1 if insulin was adjusted during stay")
    discharge_to_home: int = Field(default=1, ge=0, le=1, description="1 if discharged home, 0 if to facility")


class SHAPFactor(BaseModel):
    feature: str
    display_name: str
    value: float
    shap_value: float
    direction: str


class PredictionResponse(BaseModel):
    patient_id: int
    risk_probability: float
    risk_level: str
    shap_factors: List[SHAPFactor]
    care_plan: str
    timestamp: str


class PatientRecord(BaseModel):
    id: int
    name: str
    age: int
    input_features: dict
    risk_probability: float
    risk_level: str
    shap_factors: list
    care_plan: Optional[str] = None
    outcome: Optional[str] = None
    created_at: str


class OutcomeUpdate(BaseModel):
    outcome: str = Field(..., pattern=r'^[YN]$', description="Y = readmitted, N = not readmitted")
