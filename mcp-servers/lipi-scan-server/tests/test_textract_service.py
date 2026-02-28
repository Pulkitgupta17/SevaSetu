"""Unit tests for Textract service."""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from botocore.exceptions import ClientError

from src.textract_service import TextractService
from src.models import ExtractedText


@pytest.fixture
def textract_service():
    """Create a TextractService instance for testing."""
    with patch('boto3.client'):
        service = TextractService(region_name="us-east-1")
        return service


@pytest.fixture
def mock_textract_response():
    """Mock Textract API response."""
    return {
        'Blocks': [
            {
                'BlockType': 'LINE',
                'Text': 'Patient Name: Rajesh Kumar',
                'Confidence': 92.5,
                'Geometry': {
                    'BoundingBox': {
                        'Left': 0.1,
                        'Top': 0.1,
                        'Width': 0.5,
                        'Height': 0.05
                    }
                },
                'Page': 1
            },
            {
                'BlockType': 'LINE',
                'Text': 'Age: 45 years',
                'Confidence': 88.3,
                'Geometry': {
                    'BoundingBox': {
                        'Left': 0.1,
                        'Top': 0.2,
                        'Width': 0.3,
                        'Height': 0.05
                    }
                },
                'Page': 1
            },
            {
                'BlockType': 'WORD',  # Should be ignored
                'Text': 'Patient',
                'Confidence': 95.0
            }
        ]
    }


class TestTextractService:
    """Tests for TextractService."""
    
    @pytest.mark.asyncio
    async def test_extract_text_from_s3_success(self, textract_service, mock_textract_response):
        """Test successful text extraction from S3."""
        textract_service.textract_client.detect_document_text = Mock(
            return_value=mock_textract_response
        )
        
        result = await textract_service.extract_text_from_s3(
            bucket="test-bucket",
            document_key="test-doc.jpg",
            document_id="doc-123"
        )
        
        assert isinstance(result, ExtractedText)
        assert result.document_id == "doc-123"
        assert len(result.regions) == 2  # Only LINE blocks
        assert "Rajesh Kumar" in result.raw_text
        assert "45 years" in result.raw_text
    
    @pytest.mark.asyncio
    async def test_extract_text_from_s3_error(self, textract_service):
        """Test error handling for S3 extraction."""
        error_response = {
            'Error': {
                'Code': 'InvalidS3ObjectException',
                'Message': 'Unable to get object from S3'
            }
        }
        textract_service.textract_client.detect_document_text = Mock(
            side_effect=ClientError(error_response, 'DetectDocumentText')
        )
        
        with pytest.raises(Exception) as exc_info:
            await textract_service.extract_text_from_s3(
                bucket="test-bucket",
                document_key="invalid.jpg",
                document_id="doc-456"
            )
        
        assert "InvalidS3ObjectException" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_extract_text_from_bytes(self, textract_service, mock_textract_response):
        """Test text extraction from bytes."""
        textract_service.textract_client.detect_document_text = Mock(
            return_value=mock_textract_response
        )
        
        document_bytes = b"fake image data"
        result = await textract_service.extract_text_from_bytes(
            document_bytes=document_bytes,
            document_id="doc-789"
        )
        
        assert isinstance(result, ExtractedText)
        assert result.document_id == "doc-789"
        assert len(result.regions) == 2
    
    def test_process_textract_response(self, textract_service, mock_textract_response):
        """Test processing of Textract response."""
        result = textract_service._process_textract_response(
            mock_textract_response,
            "doc-test"
        )
        
        assert result.document_id == "doc-test"
        assert len(result.regions) == 2
        
        # Check confidence calculation
        expected_confidence = (92.5 + 88.3) / 2 / 100
        assert abs(result.confidence - expected_confidence) < 0.001
        
        # Check text combination
        assert "Patient Name: Rajesh Kumar" in result.raw_text
        assert "Age: 45 years" in result.raw_text
    
    def test_process_empty_response(self, textract_service):
        """Test processing empty Textract response."""
        empty_response = {'Blocks': []}
        
        result = textract_service._process_textract_response(
            empty_response,
            "doc-empty"
        )
        
        assert result.document_id == "doc-empty"
        assert result.confidence == 0.0
        assert result.raw_text == ""
        assert len(result.regions) == 0
    
    def test_confidence_score_conversion(self, textract_service):
        """Test confidence score conversion from 0-100 to 0-1."""
        response = {
            'Blocks': [
                {
                    'BlockType': 'LINE',
                    'Text': 'Test',
                    'Confidence': 95.0,
                    'Geometry': {'BoundingBox': {}},
                    'Page': 1
                }
            ]
        }
        
        result = textract_service._process_textract_response(response, "doc-conf")
        
        # Should be converted to 0.95
        assert result.confidence == 0.95
        assert result.regions[0].confidence == 0.95
