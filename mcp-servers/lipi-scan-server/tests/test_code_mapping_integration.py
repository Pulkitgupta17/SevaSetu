"""Integration tests for medical code mapping with entity extraction."""

import pytest
from unittest.mock import Mock, patch
from src.comprehend_medical_service import ComprehendMedicalService
from src.models import ClinicalEntities


class TestCodeMappingIntegration:
    """Test suite for integrated code mapping functionality."""
    
    @pytest.fixture
    def service(self):
        """Create a ComprehendMedicalService instance."""
        return ComprehendMedicalService(region_name="us-east-1")
    
    @pytest.mark.asyncio
    async def test_extract_entities_with_code_mapping_diagnosis(self, service):
        """Test that diagnosis entities get proper ICD-10 and SNOMED codes."""
        # Mock Comprehend Medical response
        mock_response = {
            'Entities': [
                {
                    'Type': 'DX_NAME',
                    'Category': 'MEDICAL_CONDITION',
                    'Text': 'diabetes mellitus',
                    'Score': 0.95,
                    'BeginOffset': 0,
                    'EndOffset': 17,
                    'Attributes': [],
                    'Traits': []
                }
            ]
        }
        
        with patch.object(service.comprehend_medical_client, 'detect_entities_v2', return_value=mock_response):
            entities = await service.extract_entities("Patient has diabetes mellitus")
            
            assert len(entities.diagnoses) == 1
            diagnosis = entities.diagnoses[0]
            
            # Verify diagnosis has codes
            assert diagnosis.name == "diabetes mellitus"
            assert diagnosis.icd10_code is not None
            assert diagnosis.snomed_code is not None
            assert diagnosis.icd10_code == "E11.9"
            assert diagnosis.snomed_code == "44054006"

    @pytest.mark.asyncio
    async def test_extract_entities_with_code_mapping_medication(self, service):
        """Test that medication entities get proper SNOMED codes."""
        mock_response = {
            'Entities': [
                {
                    'Type': 'MEDICATION',
                    'Category': 'MEDICATION',
                    'Text': 'paracetamol',
                    'Score': 0.92,
                    'BeginOffset': 0,
                    'EndOffset': 11,
                    'Attributes': [],
                    'Traits': []
                }
            ]
        }
        
        with patch.object(service.comprehend_medical_client, 'detect_entities_v2', return_value=mock_response):
            entities = await service.extract_entities("Prescribed paracetamol")
            
            assert len(entities.medications) == 1
            medication = entities.medications[0]
            
            # Verify medication has SNOMED code
            assert medication.name == "paracetamol"
            assert medication.snomed_code is not None
            assert medication.snomed_code == "387517004"
    
    @pytest.mark.asyncio
    async def test_extract_entities_with_code_mapping_procedure(self, service):
        """Test that procedure entities get proper codes."""
        mock_response = {
            'Entities': [
                {
                    'Type': 'PROCEDURE_NAME',
                    'Category': 'TEST_TREATMENT_PROCEDURE',
                    'Text': 'blood test',
                    'Score': 0.88,
                    'BeginOffset': 0,
                    'EndOffset': 10,
                    'Attributes': [],
                    'Traits': []
                }
            ]
        }
        
        with patch.object(service.comprehend_medical_client, 'detect_entities_v2', return_value=mock_response):
            entities = await service.extract_entities("Ordered blood test")
            
            assert len(entities.procedures) == 1
            procedure = entities.procedures[0]
            
            # Verify procedure has code
            assert procedure.name == "blood test"
            assert procedure.procedure_code is not None
    
    @pytest.mark.asyncio
    async def test_extract_entities_indian_terminology_with_codes(self, service):
        """Test that Indian medical terminology gets mapped to standard codes."""
        mock_response = {
            'Entities': [
                {
                    'Type': 'DX_NAME',
                    'Category': 'MEDICAL_CONDITION',
                    'Text': 'sugar',
                    'Score': 0.85,
                    'BeginOffset': 0,
                    'EndOffset': 5,
                    'Attributes': [],
                    'Traits': []
                },
                {
                    'Type': 'DX_NAME',
                    'Category': 'MEDICAL_CONDITION',
                    'Text': 'bp',
                    'Score': 0.82,
                    'BeginOffset': 10,
                    'EndOffset': 12,
                    'Attributes': [],
                    'Traits': []
                }
            ]
        }
        
        with patch.object(service.comprehend_medical_client, 'detect_entities_v2', return_value=mock_response):
            entities = await service.extract_entities("Patient has sugar and bp")
            
            assert len(entities.diagnoses) == 2
            
            # Check "sugar" -> diabetes
            sugar_diagnosis = entities.diagnoses[0]
            assert sugar_diagnosis.icd10_code == "E11.9"
            
            # Check "bp" -> hypertension
            bp_diagnosis = entities.diagnoses[1]
            assert bp_diagnosis.icd10_code == "I10"
    
    @pytest.mark.asyncio
    async def test_extract_entities_multiple_with_codes(self, service):
        """Test extraction of multiple entities with code mapping."""
        mock_response = {
            'Entities': [
                {
                    'Type': 'DX_NAME',
                    'Category': 'MEDICAL_CONDITION',
                    'Text': 'typhoid fever',
                    'Score': 0.93,
                    'BeginOffset': 0,
                    'EndOffset': 13,
                    'Attributes': [],
                    'Traits': []
                },
                {
                    'Type': 'MEDICATION',
                    'Category': 'MEDICATION',
                    'Text': 'azithromycin',
                    'Score': 0.91,
                    'BeginOffset': 30,
                    'EndOffset': 42,
                    'Attributes': [],
                    'Traits': []
                },
                {
                    'Type': 'PROCEDURE_NAME',
                    'Category': 'TEST_TREATMENT_PROCEDURE',
                    'Text': 'blood test',
                    'Score': 0.87,
                    'BeginOffset': 60,
                    'EndOffset': 70,
                    'Attributes': [],
                    'Traits': []
                }
            ]
        }
        
        with patch.object(service.comprehend_medical_client, 'detect_entities_v2', return_value=mock_response):
            entities = await service.extract_entities(
                "Patient diagnosed with typhoid fever. Prescribed azithromycin. Ordered blood test."
            )
            
            # Verify all entities have codes
            assert len(entities.diagnoses) == 1
            assert entities.diagnoses[0].icd10_code == "A01.0"
            assert entities.diagnoses[0].snomed_code == "4834000"
            
            assert len(entities.medications) == 1
            assert entities.medications[0].snomed_code == "387531004"
            
            assert len(entities.procedures) == 1
            assert entities.procedures[0].procedure_code is not None
    
    @pytest.mark.asyncio
    async def test_extract_entities_unknown_condition_no_codes(self, service):
        """Test that unknown conditions don't get incorrect codes."""
        mock_response = {
            'Entities': [
                {
                    'Type': 'DX_NAME',
                    'Category': 'MEDICAL_CONDITION',
                    'Text': 'rare unknown disease xyz',
                    'Score': 0.75,
                    'BeginOffset': 0,
                    'EndOffset': 24,
                    'Attributes': [],
                    'Traits': []
                }
            ]
        }
        
        with patch.object(service.comprehend_medical_client, 'detect_entities_v2', return_value=mock_response):
            entities = await service.extract_entities("Patient has rare unknown disease xyz")
            
            assert len(entities.diagnoses) == 1
            diagnosis = entities.diagnoses[0]
            
            # Unknown conditions should not have codes
            assert diagnosis.icd10_code is None
            assert diagnosis.snomed_code is None
    
    @pytest.mark.asyncio
    async def test_code_mapping_preserves_confidence(self, service):
        """Test that code mapping preserves entity extraction confidence."""
        mock_response = {
            'Entities': [
                {
                    'Type': 'DX_NAME',
                    'Category': 'MEDICAL_CONDITION',
                    'Text': 'malaria',
                    'Score': 0.88,
                    'BeginOffset': 0,
                    'EndOffset': 7,
                    'Attributes': [],
                    'Traits': []
                }
            ]
        }
        
        with patch.object(service.comprehend_medical_client, 'detect_entities_v2', return_value=mock_response):
            entities = await service.extract_entities("Patient has malaria")
            
            assert len(entities.diagnoses) == 1
            diagnosis = entities.diagnoses[0]
            
            # Confidence should be preserved from entity extraction
            assert diagnosis.confidence == 0.88
            assert diagnosis.icd10_code is not None
            assert diagnosis.snomed_code is not None
