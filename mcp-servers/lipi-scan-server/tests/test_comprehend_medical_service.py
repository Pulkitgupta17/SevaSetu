"""Unit tests for Comprehend Medical service."""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from botocore.exceptions import ClientError

from src.comprehend_medical_service import ComprehendMedicalService
from src.models import ClinicalEntities, Medication, Diagnosis, Procedure


class TestComprehendMedicalService:
    """Test suite for ComprehendMedicalService."""
    
    @pytest.fixture
    def service(self):
        """Create a ComprehendMedicalService instance for testing."""
        with patch('boto3.client'):
            return ComprehendMedicalService(region_name="us-east-1")
    
    def test_indian_drug_mappings_loaded(self, service):
        """Test that Indian drug mappings are loaded correctly."""
        assert len(service.indian_drug_mappings) > 0
        assert service.indian_drug_mappings.get("crocin") == "paracetamol"
        assert service.indian_drug_mappings.get("glycomet") == "metformin"
        assert service.indian_drug_mappings.get("telma") == "telmisartan"
    
    def test_indian_medical_terms_loaded(self, service):
        """Test that Indian medical terminology is loaded correctly."""
        assert len(service.indian_medical_terms) > 0
        assert "typhoid" in service.indian_medical_terms
        assert "dengue" in service.indian_medical_terms
        assert service.indian_medical_terms["sugar"]["standard"] == "Diabetes mellitus"
        assert service.indian_medical_terms["bp"]["icd10"] == "I10"
    
    @pytest.mark.asyncio
    async def test_extract_entities_success(self, service):
        """Test successful entity extraction."""
        # Mock Comprehend Medical response
        mock_response = {
            'Entities': [
                {
                    'Type': 'MEDICATION',
                    'Category': 'MEDICATION',
                    'Text': 'Crocin',
                    'Score': 0.95,
                    'Attributes': []
                },
                {
                    'Type': 'DX_NAME',
                    'Category': 'MEDICAL_CONDITION',
                    'Text': 'fever',
                    'Score': 0.88,
                    'Attributes': []
                }
            ]
        }
        
        service.comprehend_medical_client.detect_entities_v2 = Mock(
            return_value=mock_response
        )
        
        # Test extraction
        text = "Patient has fever. Prescribed Crocin 500mg."
        entities = await service.extract_entities(text)
        
        assert isinstance(entities, ClinicalEntities)
        assert len(entities.medications) == 1
        assert entities.medications[0].name == "Crocin"
        assert entities.medications[0].generic_name == "paracetamol"
        assert len(entities.diagnoses) == 1
        assert entities.diagnoses[0].name == "fever"
    
    @pytest.mark.asyncio
    async def test_extract_entities_with_indian_diagnosis(self, service):
        """Test entity extraction with Indian medical terminology."""
        mock_response = {
            'Entities': [
                {
                    'Type': 'DX_NAME',
                    'Category': 'MEDICAL_CONDITION',
                    'Text': 'typhoid',
                    'Score': 0.92,
                    'Attributes': []
                }
            ]
        }
        
        service.comprehend_medical_client.detect_entities_v2 = Mock(
            return_value=mock_response
        )
        
        text = "Patient diagnosed with typhoid."
        entities = await service.extract_entities(text)
        
        assert len(entities.diagnoses) == 1
        diagnosis = entities.diagnoses[0]
        assert diagnosis.name == "Typhoid fever"
        assert diagnosis.icd10_code == "A01.0"
        assert diagnosis.snomed_code == "4834000"
    
    @pytest.mark.asyncio
    async def test_extract_entities_with_dosage(self, service):
        """Test entity extraction with dosage information."""
        mock_response = {
            'Entities': [
                {
                    'Type': 'MEDICATION',
                    'Category': 'MEDICATION',
                    'Text': 'Amoxicillin',
                    'Score': 0.96,
                    'BeginOffset': 10,
                    'Attributes': []
                },
                {
                    'Type': 'DOSAGE',
                    'Category': 'MEDICATION',
                    'Text': '500mg',
                    'Score': 0.94,
                    'BeginOffset': 22,
                    'Attributes': []
                },
                {
                    'Type': 'FREQUENCY',
                    'Category': 'MEDICATION',
                    'Text': 'twice daily',
                    'Score': 0.91,
                    'BeginOffset': 28,
                    'Attributes': []
                }
            ]
        }
        
        service.comprehend_medical_client.detect_entities_v2 = Mock(
            return_value=mock_response
        )
        
        text = "Prescribe Amoxicillin 500mg twice daily."
        entities = await service.extract_entities(text)
        
        assert len(entities.medications) == 1
        assert entities.medications[0].name == "Amoxicillin"
        assert len(entities.dosages) == 1
        dosage = entities.dosages[0]
        assert dosage.medication.lower() == "amoxicillin"
        assert "500mg" in dosage.amount
        assert "twice daily" in dosage.frequency
    
    @pytest.mark.asyncio
    async def test_extract_entities_with_procedure(self, service):
        """Test entity extraction with procedures."""
        mock_response = {
            'Entities': [
                {
                    'Type': 'PROCEDURE_NAME',
                    'Category': 'TEST_TREATMENT_PROCEDURE',
                    'Text': 'blood test',
                    'Score': 0.89,
                    'Attributes': []
                }
            ]
        }
        
        service.comprehend_medical_client.detect_entities_v2 = Mock(
            return_value=mock_response
        )
        
        text = "Ordered blood test for patient."
        entities = await service.extract_entities(text)
        
        assert len(entities.procedures) == 1
        assert entities.procedures[0].name == "blood test"
        assert entities.procedures[0].confidence == 0.89
    
    @pytest.mark.asyncio
    async def test_extract_entities_with_instructions(self, service):
        """Test extraction of medical instructions."""
        mock_response = {
            'Entities': []
        }
        
        service.comprehend_medical_client.detect_entities_v2 = Mock(
            return_value=mock_response
        )
        
        text = "Take medication with food. Avoid alcohol. Rest for 3 days."
        entities = await service.extract_entities(text)
        
        # Instructions are extracted via pattern matching
        assert len(entities.instructions) > 0
        
        # Check for dietary instruction
        dietary_instructions = [
            i for i in entities.instructions if i.category == 'dietary'
        ]
        assert len(dietary_instructions) > 0
        
        # Check for activity instruction
        activity_instructions = [
            i for i in entities.instructions if i.category == 'activity'
        ]
        assert len(activity_instructions) > 0
    
    @pytest.mark.asyncio
    async def test_extract_entities_api_error(self, service):
        """Test handling of Comprehend Medical API errors."""
        # Mock API error
        error_response = {
            'Error': {
                'Code': 'InvalidRequestException',
                'Message': 'Invalid text input'
            }
        }
        service.comprehend_medical_client.detect_entities_v2 = Mock(
            side_effect=ClientError(error_response, 'detect_entities_v2')
        )
        
        text = "Test text"
        
        with pytest.raises(Exception) as exc_info:
            await service.extract_entities(text)
        
        assert "Comprehend Medical error" in str(exc_info.value)
        assert "InvalidRequestException" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_extract_entities_empty_text(self, service):
        """Test entity extraction with empty text."""
        mock_response = {
            'Entities': []
        }
        
        service.comprehend_medical_client.detect_entities_v2 = Mock(
            return_value=mock_response
        )
        
        text = ""
        entities = await service.extract_entities(text)
        
        assert isinstance(entities, ClinicalEntities)
        assert len(entities.medications) == 0
        assert len(entities.diagnoses) == 0
        assert len(entities.procedures) == 0
    
    def test_process_medication_with_generic_name(self, service):
        """Test medication processing with generic name attribute."""
        entity = {
            'Type': 'MEDICATION',
            'Text': 'Augmentin',
            'Score': 0.95,
            'Attributes': [
                {
                    'Type': 'GENERIC_NAME',
                    'Text': 'amoxicillin-clavulanate'
                }
            ]
        }
        
        medication = service._process_medication(entity, 'Augmentin', 0.95)
        
        assert medication.name == "Augmentin"
        assert medication.generic_name == "amoxicillin-clavulanate"
        assert medication.confidence == 0.95
    
    def test_process_diagnosis_with_indian_term(self, service):
        """Test diagnosis processing with Indian medical terminology."""
        entity = {
            'Type': 'DX_NAME',
            'Text': 'dengue',
            'Score': 0.91,
            'Attributes': []
        }
        
        diagnosis = service._process_diagnosis(entity, 'dengue', 0.91)
        
        assert diagnosis.name == "Dengue fever"
        assert diagnosis.icd10_code == "A90"
        assert diagnosis.snomed_code == "38362002"
        assert diagnosis.confidence == 0.91
    
    def test_find_related_medication(self, service):
        """Test finding related medication for dosage."""
        medications = [
            Medication(name="Aspirin", confidence=0.9),
            Medication(name="Metformin", confidence=0.92)
        ]
        
        dosage_entity = {
            'BeginOffset': 30
        }
        
        original_text = "Patient taking Aspirin 100mg daily and Metformin 500mg."
        
        related_med = service._find_related_medication(
            dosage_entity, 
            medications, 
            original_text
        )
        
        # Should find Aspirin as it appears before offset 30
        assert related_med == "Aspirin"
    
    def test_create_dosage_objects(self, service):
        """Test creation of dosage objects from collected information."""
        medication_dosage_map = {
            'aspirin': [
                {'type': 'DOSAGE', 'text': '100mg', 'confidence': 0.94},
                {'type': 'FREQUENCY', 'text': 'once daily', 'confidence': 0.92}
            ],
            'metformin': [
                {'type': 'STRENGTH', 'text': '500mg', 'confidence': 0.95},
                {'type': 'FREQUENCY', 'text': 'twice daily', 'confidence': 0.91},
                {'type': 'DURATION', 'text': '30 days', 'confidence': 0.89}
            ]
        }
        
        dosages = service._create_dosage_objects(medication_dosage_map)
        
        assert len(dosages) == 2
        
        # Check aspirin dosage
        aspirin_dosage = next(d for d in dosages if d.medication == 'aspirin')
        assert '100mg' in aspirin_dosage.amount
        assert 'once daily' in aspirin_dosage.frequency
        
        # Check metformin dosage
        metformin_dosage = next(d for d in dosages if d.medication == 'metformin')
        assert '500mg' in metformin_dosage.amount
        assert 'twice daily' in metformin_dosage.frequency
        assert '30 days' in metformin_dosage.frequency
    
    def test_extract_instructions_dietary(self, service):
        """Test extraction of dietary instructions."""
        text = "Avoid spicy food. Drink plenty of water. Take with meals."
        
        instructions = service._extract_instructions(text)
        
        dietary_instructions = [
            i for i in instructions if i.category == 'dietary'
        ]
        assert len(dietary_instructions) > 0
    
    def test_extract_instructions_activity(self, service):
        """Test extraction of activity instructions."""
        text = "Complete bed rest for 5 days. Avoid strenuous exercise."
        
        instructions = service._extract_instructions(text)
        
        activity_instructions = [
            i for i in instructions if i.category == 'activity'
        ]
        assert len(activity_instructions) > 0
    
    def test_extract_instructions_follow_up(self, service):
        """Test extraction of follow-up instructions."""
        text = "Follow up after 1 week. Review blood test results."
        
        instructions = service._extract_instructions(text)
        
        follow_up_instructions = [
            i for i in instructions if i.category == 'follow-up'
        ]
        assert len(follow_up_instructions) > 0
