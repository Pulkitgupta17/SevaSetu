"""Unit tests for data models."""

import pytest
from pydantic import ValidationError

from src.models import (
    TextRegion,
    ExtractedText,
    Medication,
    Diagnosis,
    Procedure,
    ClinicalEntities,
    ValidationResult
)


class TestTextRegion:
    """Tests for TextRegion model."""
    
    def test_valid_text_region(self):
        """Test creating a valid text region."""
        region = TextRegion(
            text="Patient Name: John Doe",
            confidence=0.95,
            bounding_box={"Left": 0.1, "Top": 0.2, "Width": 0.3, "Height": 0.05},
            page=1
        )
        
        assert region.text == "Patient Name: John Doe"
        assert region.confidence == 0.95
        assert region.page == 1
    
    def test_confidence_bounds(self):
        """Test confidence score validation."""
        # Valid confidence
        region = TextRegion(
            text="Test",
            confidence=0.5,
            bounding_box={},
            page=1
        )
        assert region.confidence == 0.5
        
        # Invalid confidence (too high)
        with pytest.raises(ValidationError):
            TextRegion(
                text="Test",
                confidence=1.5,
                bounding_box={},
                page=1
            )
        
        # Invalid confidence (negative)
        with pytest.raises(ValidationError):
            TextRegion(
                text="Test",
                confidence=-0.1,
                bounding_box={},
                page=1
            )


class TestExtractedText:
    """Tests for ExtractedText model."""
    
    def test_valid_extracted_text(self):
        """Test creating valid extracted text."""
        regions = [
            TextRegion(
                text="Line 1",
                confidence=0.9,
                bounding_box={},
                page=1
            ),
            TextRegion(
                text="Line 2",
                confidence=0.85,
                bounding_box={},
                page=1
            )
        ]
        
        extracted = ExtractedText(
            document_id="doc-123",
            raw_text="Line 1\nLine 2",
            confidence=0.875,
            regions=regions
        )
        
        assert extracted.document_id == "doc-123"
        assert extracted.confidence == 0.875
        assert len(extracted.regions) == 2
    
    def test_empty_regions(self):
        """Test extracted text with no regions."""
        extracted = ExtractedText(
            document_id="doc-456",
            raw_text="",
            confidence=0.0,
            regions=[]
        )
        
        assert len(extracted.regions) == 0
        assert extracted.raw_text == ""


class TestMedication:
    """Tests for Medication model."""
    
    def test_valid_medication(self):
        """Test creating a valid medication."""
        med = Medication(
            name="Paracetamol",
            generic_name="Acetaminophen",
            confidence=0.92,
            icd10_code="N02BE01",
            snomed_code="387517004"
        )
        
        assert med.name == "Paracetamol"
        assert med.generic_name == "Acetaminophen"
        assert med.confidence == 0.92
    
    def test_medication_without_codes(self):
        """Test medication without medical codes."""
        med = Medication(
            name="Aspirin",
            confidence=0.88
        )
        
        assert med.name == "Aspirin"
        assert med.icd10_code is None
        assert med.snomed_code is None


class TestClinicalEntities:
    """Tests for ClinicalEntities model."""
    
    def test_empty_entities(self):
        """Test creating empty clinical entities."""
        entities = ClinicalEntities()
        
        assert len(entities.medications) == 0
        assert len(entities.diagnoses) == 0
        assert len(entities.procedures) == 0
    
    def test_entities_with_data(self):
        """Test clinical entities with data."""
        entities = ClinicalEntities(
            medications=[
                Medication(name="Med1", confidence=0.9),
                Medication(name="Med2", confidence=0.85)
            ],
            diagnoses=[
                Diagnosis(name="Diagnosis1", confidence=0.95)
            ]
        )
        
        assert len(entities.medications) == 2
        assert len(entities.diagnoses) == 1
        assert len(entities.procedures) == 0


class TestValidationResult:
    """Tests for ValidationResult model."""
    
    def test_valid_result(self):
        """Test creating a valid validation result."""
        result = ValidationResult(
            is_valid=True,
            errors=[],
            warnings=["Low confidence on medication name"],
            confidence_score=0.87
        )
        
        assert result.is_valid is True
        assert len(result.errors) == 0
        assert len(result.warnings) == 1
    
    def test_invalid_result(self):
        """Test creating an invalid validation result."""
        result = ValidationResult(
            is_valid=False,
            errors=["Missing required field: diagnosis"],
            warnings=[],
            confidence_score=0.45
        )
        
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert result.confidence_score == 0.45
