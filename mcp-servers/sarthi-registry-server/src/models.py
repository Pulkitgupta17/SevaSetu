"""Data models for Scheme Sarthi MCP Server."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class MedicalCodes(BaseModel):
    """Medical codes for benefit search."""
    
    icd10_codes: List[str] = Field(default_factory=list, description="ICD-10 diagnosis codes")
    snomed_codes: List[str] = Field(default_factory=list, description="SNOMED clinical codes")
    procedure_codes: List[str] = Field(default_factory=list, description="Procedure codes")


class Benefit(BaseModel):
    """PM-JAY benefit package details."""
    
    package_code: str = Field(description="Unique package code")
    package_name: str = Field(description="Package name")
    procedure_code: str = Field(description="Procedure code")
    procedure_name: str = Field(description="Procedure name")
    package_rate: float = Field(description="Package rate in INR")
    pre_auth_required: bool = Field(description="Whether pre-authorization is required")
    follow_up_days: int = Field(default=0, description="Follow-up period in days")
    hospital_tier: str = Field(description="Hospital tier: primary, secondary, or tertiary")
    specialty: str = Field(description="Medical specialty")
    eligibility_criteria: List[str] = Field(default_factory=list, description="Eligibility requirements")
    icd10_mapping: List[str] = Field(default_factory=list, description="Mapped ICD-10 codes")
    snomed_mapping: List[str] = Field(default_factory=list, description="Mapped SNOMED codes")
    restrictions: Optional[Dict[str, Any]] = Field(None, description="Age, gender, or other restrictions")
    implant_data: Optional[Dict[str, Any]] = Field(None, description="Implant codes and rates if applicable")


class BenefitMatches(BaseModel):
    """Collection of benefit matches."""
    
    direct_matches: List[Benefit] = Field(default_factory=list, description="Direct benefit matches")
    related_benefits: List[Benefit] = Field(default_factory=list, description="Related benefits")
    total_coverage: float = Field(default=0.0, description="Total coverage amount in INR")
    eligibility_requirements: List[str] = Field(default_factory=list, description="Common eligibility requirements")


class EligibilityResult(BaseModel):
    """Patient eligibility validation result."""
    
    patient_id: str = Field(description="Patient identifier (ABHA ID)")
    eligible_benefits: List[Benefit] = Field(default_factory=list, description="Benefits patient is eligible for")
    ineligible_benefits: List[Dict[str, Any]] = Field(default_factory=list, description="Benefits with eligibility issues")
    total_eligible_coverage: float = Field(default=0.0, description="Total eligible coverage in INR")
    validation_notes: List[str] = Field(default_factory=list, description="Validation notes and warnings")


class AlternativeProcedure(BaseModel):
    """Alternative procedure suggestion."""
    
    procedure_name: str = Field(description="Procedure name")
    package_code: str = Field(description="Package code")
    package_rate: float = Field(description="Package rate in INR")
    similarity_score: float = Field(ge=0.0, le=1.0, description="Similarity score (0-1)")
    pre_auth_required: bool = Field(description="Whether pre-authorization is required")
    hospital_tier: str = Field(description="Hospital tier")
    specialty: str = Field(description="Medical specialty")


class AlternativeProcedures(BaseModel):
    """Collection of alternative procedure suggestions."""
    
    query: str = Field(description="Original procedure query")
    alternatives: List[AlternativeProcedure] = Field(default_factory=list, description="Alternative procedures")
    search_method: str = Field(default="semantic", description="Search method used")
