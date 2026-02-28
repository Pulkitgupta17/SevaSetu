"""Integration tests for MCP server with entity extraction."""

import pytest
from unittest.mock import Mock, patch, AsyncMock

from src.server import LipiScanServer
from src.models import ClinicalEntities, Medication, Diagnosis


class TestServerIntegration:
    """Integration tests for the complete server workflow."""
    
    @pytest.fixture
    def server(self):
        """Create a LipiScanServer instance for testing."""
        with patch('boto3.client'):
            return LipiScanServer()
    
    @pytest.mark.asyncio
    async def test_identify_entities_integration(self, server):
        """Test the complete entity identification workflow."""
        # Mock Comprehend Medical response
        mock_response = {
            'Entities': [
                {
                    'Type': 'MEDICATION',
                    'Category': 'MEDICATION',
                    'Text': 'Crocin',
                    'Score': 0.95,
                    'BeginOffset': 20,
                    'Attributes': []
                },
                {
                    'Type': 'DOSAGE',
                    'Category': 'MEDICATION',
                    'Text': '500mg',
                    'Score': 0.93,
                    'BeginOffset': 27,
                    'Attributes': []
                },
                {
                    'Type': 'FREQUENCY',
                    'Category': 'MEDICATION',
                    'Text': 'twice daily',
                    'Score': 0.91,
                    'BeginOffset': 33,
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
        
        server.comprehend_medical_service.comprehend_medical_client.detect_entities_v2 = Mock(
            return_value=mock_response
        )
        
        # Test entity identification
        arguments = {
            'text': 'Patient has fever. Prescribed Crocin 500mg twice daily.'
        }
        
        result = await server._identify_entities(arguments)
        
        assert len(result) == 1
        response_text = result[0].text
        
        # Verify response contains expected information
        assert 'MEDICATIONS' in response_text
        assert 'DIAGNOSES' in response_text
        assert 'DOSAGES' in response_text
        assert 'Crocin' in response_text
        assert 'paracetamol' in response_text  # Generic name from Indian mapping
        assert 'fever' in response_text
        assert 'twice daily' in response_text
        
        # Verify dosage was created
        assert 'crocin:' in response_text.lower()
    
    @pytest.mark.asyncio
    async def test_identify_entities_with_indian_terms(self, server):
        """Test entity identification with Indian medical terminology."""
        mock_response = {
            'Entities': [
                {
                    'Type': 'MEDICATION',
                    'Category': 'MEDICATION',
                    'Text': 'Glycomet',
                    'Score': 0.94,
                    'BeginOffset': 30,
                    'Attributes': []
                },
                {
                    'Type': 'DX_NAME',
                    'Category': 'MEDICAL_CONDITION',
                    'Text': 'sugar',
                    'Score': 0.89,
                    'BeginOffset': 10,
                    'Attributes': []
                }
            ]
        }
        
        server.comprehend_medical_service.comprehend_medical_client.detect_entities_v2 = Mock(
            return_value=mock_response
        )
        
        arguments = {
            'text': 'Patient has sugar problem. Prescribed Glycomet.'
        }
        
        result = await server._identify_entities(arguments)
        response_text = result[0].text
        
        # Verify Indian drug name mapping
        assert 'Glycomet' in response_text
        assert 'metformin' in response_text
        
        # Verify Indian medical term standardization
        assert 'Diabetes mellitus' in response_text
        assert 'E11.9' in response_text  # ICD-10 code
    
    @pytest.mark.asyncio
    async def test_identify_entities_error_handling(self, server):
        """Test error handling in entity identification."""
        from botocore.exceptions import ClientError
        
        error_response = {
            'Error': {
                'Code': 'ThrottlingException',
                'Message': 'Rate exceeded'
            }
        }
        
        server.comprehend_medical_service.comprehend_medical_client.detect_entities_v2 = Mock(
            side_effect=ClientError(error_response, 'detect_entities_v2')
        )
        
        arguments = {'text': 'Test text'}
        
        result = await server._identify_entities(arguments)
        response_text = result[0].text
        
        assert 'Error identifying entities' in response_text
        assert 'ThrottlingException' in response_text
    
    @pytest.mark.asyncio
    async def test_validate_extraction_success(self, server):
        """Test validation of extracted entities."""
        entities_dict = {
            'medications': [
                {
                    'name': 'Aspirin',
                    'generic_name': 'acetylsalicylic acid',
                    'confidence': 0.95,
                    'icd10_code': None,
                    'snomed_code': None
                }
            ],
            'diagnoses': [
                {
                    'name': 'Hypertension',
                    'confidence': 0.92,
                    'icd10_code': 'I10',
                    'snomed_code': '38341003'
                }
            ],
            'procedures': [],
            'dosages': [
                {
                    'medication': 'Aspirin',
                    'amount': '100mg',
                    'frequency': 'once daily',
                    'confidence': 0.90
                }
            ],
            'instructions': []
        }
        
        arguments = {'entities': entities_dict}
        
        result = await server._validate_extraction(arguments)
        response_text = result[0].text
        
        assert '✓ VALID' in response_text
        assert 'Medications: 1' in response_text
        assert 'Diagnoses: 1' in response_text
        assert 'Dosages: 1' in response_text
    
    @pytest.mark.asyncio
    async def test_validate_extraction_with_warnings(self, server):
        """Test validation with low confidence entities."""
        entities_dict = {
            'medications': [
                {
                    'name': 'Unknown Drug',
                    'generic_name': None,
                    'confidence': 0.65,  # Moderate confidence
                    'icd10_code': None,
                    'snomed_code': None
                }
            ],
            'diagnoses': [],
            'procedures': [],
            'dosages': [],
            'instructions': []
        }
        
        arguments = {'entities': entities_dict}
        
        result = await server._validate_extraction(arguments)
        response_text = result[0].text
        
        assert 'WARNINGS' in response_text
        assert 'moderate confidence' in response_text.lower()
    
    @pytest.mark.asyncio
    async def test_validate_extraction_with_errors(self, server):
        """Test validation with invalid entities."""
        entities_dict = {
            'medications': [
                {
                    'name': 'Test Med',
                    'generic_name': None,
                    'confidence': 0.35,  # Low confidence - below threshold
                    'icd10_code': None,
                    'snomed_code': None
                }
            ],
            'diagnoses': [],
            'procedures': [],
            'dosages': [
                {
                    'medication': 'NonExistent',  # References unknown medication
                    'amount': '100mg',
                    'frequency': 'daily',
                    'confidence': 0.80
                }
            ],
            'instructions': []
        }
        
        arguments = {'entities': entities_dict}
        
        result = await server._validate_extraction(arguments)
        response_text = result[0].text
        
        assert '✗ INVALID' in response_text
        assert 'ERRORS' in response_text
        assert 'low confidence' in response_text.lower()
    
    @pytest.mark.asyncio
    async def test_validate_extraction_orphaned_dosage(self, server):
        """Test validation detects orphaned dosages."""
        entities_dict = {
            'medications': [
                {
                    'name': 'Aspirin',
                    'generic_name': None,
                    'confidence': 0.90,
                    'icd10_code': None,
                    'snomed_code': None
                }
            ],
            'diagnoses': [],
            'procedures': [],
            'dosages': [
                {
                    'medication': 'Metformin',  # Not in medications list
                    'amount': '500mg',
                    'frequency': 'twice daily',
                    'confidence': 0.85
                }
            ],
            'instructions': []
        }
        
        arguments = {'entities': entities_dict}
        
        result = await server._validate_extraction(arguments)
        response_text = result[0].text
        
        assert 'WARNINGS' in response_text
        assert 'unknown medication' in response_text.lower()
        assert 'Metformin' in response_text
    
    @pytest.mark.asyncio
    async def test_validate_extraction_empty_entities(self, server):
        """Test validation with no entities extracted."""
        entities_dict = {
            'medications': [],
            'diagnoses': [],
            'procedures': [],
            'dosages': [],
            'instructions': []
        }
        
        arguments = {'entities': entities_dict}
        
        result = await server._validate_extraction(arguments)
        response_text = result[0].text
        
        assert 'WARNINGS' in response_text
        assert 'No clinical entities extracted' in response_text
