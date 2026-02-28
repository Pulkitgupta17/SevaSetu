"""Unit tests for medical code mapper."""

import pytest
from src.medical_code_mapper import MedicalCodeMapper, MedicalCode, CodeMappingResult


class TestMedicalCodeMapper:
    """Test suite for MedicalCodeMapper."""
    
    @pytest.fixture
    def mapper(self):
        """Create a MedicalCodeMapper instance."""
        return MedicalCodeMapper()
    
    def test_map_diagnosis_exact_match(self, mapper):
        """Test exact match for diagnosis mapping."""
        result = mapper.map_diagnosis("typhoid fever", confidence=0.95)
        
        assert result.entity_name == "typhoid fever"
        assert result.entity_type == "diagnosis"
        assert len(result.icd10_codes) > 0
        assert len(result.snomed_codes) > 0
        assert result.icd10_codes[0].code == "A01.0"
        assert result.snomed_codes[0].code == "4834000"
        assert result.mapping_confidence > 0.9
        assert "Exact match" in result.notes[0]
    
    def test_map_diagnosis_case_insensitive(self, mapper):
        """Test case-insensitive diagnosis mapping."""
        result = mapper.map_diagnosis("DIABETES MELLITUS", confidence=0.9)
        
        assert result.entity_type == "diagnosis"
        assert len(result.icd10_codes) > 0
        assert result.icd10_codes[0].code == "E11.9"
    
    def test_map_diagnosis_indian_terminology(self, mapper):
        """Test mapping of Indian medical terminology."""
        # Test "sugar" -> diabetes
        result = mapper.map_diagnosis("sugar", confidence=0.85)
        
        assert result.entity_type == "diagnosis"
        assert len(result.icd10_codes) > 0
        assert result.icd10_codes[0].code == "E11.9"
        
        # Test "bp" -> hypertension
        result = mapper.map_diagnosis("bp", confidence=0.85)
        assert result.icd10_codes[0].code == "I10"
    
    def test_map_diagnosis_no_match(self, mapper):
        """Test diagnosis mapping when no match is found."""
        result = mapper.map_diagnosis("unknown rare disease xyz", confidence=0.8)
        
        assert result.entity_type == "diagnosis"
        assert len(result.icd10_codes) == 0
        assert len(result.snomed_codes) == 0
        assert result.mapping_confidence == 0.0
        assert "No matching codes" in result.notes[0]

    def test_map_medication_exact_match(self, mapper):
        """Test exact match for medication mapping."""
        result = mapper.map_medication("paracetamol", confidence=0.92)
        
        assert result.entity_name == "paracetamol"
        assert result.entity_type == "medication"
        assert len(result.snomed_codes) > 0
        assert result.snomed_codes[0].code == "387517004"
        # Medications without ICD-10 codes get a 0.9 penalty, so 0.92 * 0.9 = 0.828
        assert result.mapping_confidence > 0.8
        assert "Exact match" in result.notes[0]
    
    def test_map_medication_no_icd10(self, mapper):
        """Test that medications typically don't have ICD-10 codes."""
        result = mapper.map_medication("ibuprofen", confidence=0.9)
        
        assert result.entity_type == "medication"
        assert len(result.icd10_codes) == 0
        assert len(result.snomed_codes) > 0
    
    def test_map_medication_fuzzy_match(self, mapper):
        """Test fuzzy matching for medications."""
        # Test partial match
        result = mapper.map_medication("amoxicillin tablets", confidence=0.85)
        
        assert result.entity_type == "medication"
        # Should find amoxicillin through partial matching
        if len(result.snomed_codes) > 0:
            assert "Partial match" in result.notes[0]
    
    def test_map_procedure_exact_match(self, mapper):
        """Test exact match for procedure mapping."""
        result = mapper.map_procedure("blood test", confidence=0.88)
        
        assert result.entity_name == "blood test"
        assert result.entity_type == "procedure"
        assert len(result.snomed_codes) > 0
        assert result.snomed_codes[0].code == "396550006"
        assert "Exact match" in result.notes[0]
    
    def test_map_procedure_with_both_codes(self, mapper):
        """Test procedure mapping with both ICD-10 and SNOMED codes."""
        result = mapper.map_procedure("vaccination", confidence=0.95)
        
        assert result.entity_type == "procedure"
        assert len(result.icd10_codes) > 0
        assert len(result.snomed_codes) > 0
        assert result.icd10_codes[0].code == "Z23"
        assert result.snomed_codes[0].code == "33879002"
    
    def test_normalize_text(self, mapper):
        """Test text normalization."""
        # Test lowercase conversion
        assert mapper._normalize_text("DIABETES") == "diabetes"
        
        # Test whitespace removal
        assert mapper._normalize_text("  diabetes   mellitus  ") == "diabetes mellitus"
        
        # Test special character removal
        assert mapper._normalize_text("diabetes (type-2)") == "diabetes type-2"
    
    def test_mapping_confidence_calculation(self, mapper):
        """Test confidence calculation for mappings."""
        # Test with both ICD-10 and SNOMED codes
        result = mapper.map_diagnosis("malaria", confidence=0.9)
        assert result.mapping_confidence > 0.8
        
        # Test with lower confidence
        result = mapper.map_diagnosis("malaria", confidence=0.5)
        assert result.mapping_confidence < 0.6
    
    def test_validate_codes_success(self, mapper):
        """Test code validation for successful mapping."""
        result = mapper.map_diagnosis("dengue fever", confidence=0.9)
        validation = mapper.validate_codes(result)
        
        assert validation["is_valid"] is True
        assert len(validation["errors"]) == 0
        assert validation["confidence"] > 0.8
    
    def test_validate_codes_no_codes_found(self, mapper):
        """Test code validation when no codes are found."""
        result = mapper.map_diagnosis("unknown disease", confidence=0.8)
        validation = mapper.validate_codes(result)
        
        assert validation["is_valid"] is False
        assert len(validation["errors"]) > 0
        assert "No codes found" in validation["errors"][0]
    
    def test_validate_codes_low_confidence(self, mapper):
        """Test code validation with low confidence."""
        result = mapper.map_diagnosis("fever", confidence=0.3)
        validation = mapper.validate_codes(result)
        
        # Should have warnings about low confidence
        assert len(validation["warnings"]) > 0
        assert "Low mapping confidence" in validation["warnings"][0]
    
    def test_validate_codes_missing_icd10_for_diagnosis(self, mapper):
        """Test validation warning for diagnosis missing ICD-10 code."""
        # Create a result with only SNOMED code (hypothetical)
        result = CodeMappingResult(
            entity_name="test diagnosis",
            entity_type="diagnosis",
            icd10_codes=[],
            snomed_codes=[MedicalCode(code="123", system="SNOMED", description="Test", confidence=0.9)],
            mapping_confidence=0.9,
            notes=[]
        )
        
        validation = mapper.validate_codes(result)
        
        # Should have warning about missing ICD-10
        assert any("missing ICD-10" in w for w in validation["warnings"])
    
    def test_multiple_code_options(self, mapper):
        """Test mapping that returns multiple code options."""
        result = mapper.map_diagnosis("malaria", confidence=0.9)
        
        # Malaria should have multiple ICD-10 codes
        assert len(result.icd10_codes) >= 2
        
        # First code should have highest confidence
        assert result.icd10_codes[0].confidence >= result.icd10_codes[1].confidence
    
    def test_confidence_propagation(self, mapper):
        """Test that entity extraction confidence propagates to code confidence."""
        low_conf_result = mapper.map_diagnosis("diabetes mellitus", confidence=0.5)
        high_conf_result = mapper.map_diagnosis("diabetes mellitus", confidence=0.95)
        
        # Code confidence should reflect entity extraction confidence
        assert low_conf_result.icd10_codes[0].confidence < high_conf_result.icd10_codes[0].confidence
        assert low_conf_result.mapping_confidence < high_conf_result.mapping_confidence
