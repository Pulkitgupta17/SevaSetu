"""Data models for Lipi-Scan Scribe MCP Server."""

from typing import List, Optional
from pydantic import BaseModel, Field


class TextRegion(BaseModel):
    """Represents a region of extracted text with location and confidence."""
    
    text: str = Field(description="Extracted text from the region")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score (0-1)")
    bounding_box: dict = Field(description="Bounding box coordinates")
    page: int = Field(ge=1, description="Page number")


class ExtractedText(BaseModel):
    """Result of OCR text extraction from a document."""
    
    document_id: str = Field(description="Unique document identifier")
    raw_text: str = Field(description="Complete extracted text")
    confidence: float = Field(ge=0.0, le=1.0, description="Overall confidence score")
    regions: List[TextRegion] = Field(default_factory=list, description="Text regions with locations")


class Medication(BaseModel):
    """Extracted medication information."""
    
    name: str = Field(description="Medication name")
    generic_name: Optional[str] = Field(None, description="Generic medication name")
    confidence: float = Field(ge=0.0, le=1.0, description="Extraction confidence")
    icd10_code: Optional[str] = Field(None, description="ICD-10 code if applicable")
    snomed_code: Optional[str] = Field(None, description="SNOMED code if applicable")


class Diagnosis(BaseModel):
    """Extracted diagnosis information."""
    
    name: str = Field(description="Diagnosis name")
    confidence: float = Field(ge=0.0, le=1.0, description="Extraction confidence")
    icd10_code: Optional[str] = Field(None, description="ICD-10 code")
    snomed_code: Optional[str] = Field(None, description="SNOMED code")


class Procedure(BaseModel):
    """Extracted procedure information."""
    
    name: str = Field(description="Procedure name")
    confidence: float = Field(ge=0.0, le=1.0, description="Extraction confidence")
    procedure_code: Optional[str] = Field(None, description="Procedure code")


class Dosage(BaseModel):
    """Extracted dosage information."""
    
    medication: str = Field(description="Associated medication")
    amount: str = Field(description="Dosage amount")
    frequency: str = Field(description="Dosage frequency")
    confidence: float = Field(ge=0.0, le=1.0, description="Extraction confidence")


class Instruction(BaseModel):
    """Extracted medical instruction."""
    
    text: str = Field(description="Instruction text")
    category: str = Field(description="Instruction category (e.g., 'dietary', 'activity')")
    confidence: float = Field(ge=0.0, le=1.0, description="Extraction confidence")


class ClinicalEntities(BaseModel):
    """Collection of extracted clinical entities."""
    
    medications: List[Medication] = Field(default_factory=list)
    diagnoses: List[Diagnosis] = Field(default_factory=list)
    procedures: List[Procedure] = Field(default_factory=list)
    dosages: List[Dosage] = Field(default_factory=list)
    instructions: List[Instruction] = Field(default_factory=list)


class ValidationResult(BaseModel):
    """Result of entity validation."""
    
    is_valid: bool = Field(description="Whether entities are valid")
    errors: List[str] = Field(default_factory=list, description="Validation errors")
    warnings: List[str] = Field(default_factory=list, description="Validation warnings")
    confidence_score: float = Field(ge=0.0, le=1.0, description="Overall validation confidence")
