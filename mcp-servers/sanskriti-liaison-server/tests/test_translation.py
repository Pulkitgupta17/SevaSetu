"""Unit tests for translation service."""

import pytest
from unittest.mock import Mock, patch, MagicMock
import json

from src.models import MedicalContent, TranslatedContent, Analogy, CulturalContext
from src.bedrock_translator import BedrockTranslator


class TestBedrockTranslator:
    """Tests for BedrockTranslator."""
    
    @pytest.fixture
    def mock_bedrock_client(self):
        """Create mock Bedrock client."""
        with patch('boto3.client') as mock_client:
            mock_runtime = MagicMock()
            mock_client.return_value = mock_runtime
            yield mock_runtime
    
    @pytest.fixture
    def translator(self, mock_bedrock_client):
        """Create BedrockTranslator instance with mocked client."""
        return BedrockTranslator()
    
    @pytest.fixture
    def sample_medical_content(self):
        """Create sample medical content."""
        return MedicalContent(
            diagnosis="Type 2 Diabetes Mellitus",
            treatment="Metformin 500mg twice daily",
            instructions=["Take with meals", "Monitor blood sugar daily"],
            benefits="Covered under PM-JAY package PKG001"
        )
    
    def test_build_translation_prompt(self, translator, sample_medical_content):
        """Test building translation prompt."""
        prompt = translator._build_translation_prompt(
            sample_medical_content,
            "hindi",
            "basic"
        )
        
        assert "Hindi (हिंदी)" in prompt
        assert "Type 2 Diabetes Mellitus" in prompt
        assert "Metformin" in prompt
        assert "basic" in prompt
        assert "JSON format" in prompt
    
    def test_build_analogy_prompt(self, translator):
        """Test building analogy prompt."""
        cultural_context = CulturalContext(
            context_type="farming",
            language="hindi",
            region="Uttar Pradesh"
        )
        
        prompt = translator._build_analogy_prompt(
            "diabetes",
            cultural_context
        )
        
        assert "diabetes" in prompt
        assert "farming" in prompt
        assert "Hindi (हिंदी)" in prompt
        assert "Uttar Pradesh" in prompt
    
    def test_parse_translation_response_with_valid_json(self, translator):
        """Test parsing valid translation response."""
        response = {
            "content": [{
                "text": json.dumps({
                    "translated_text": "मधुमेह एक बीमारी है",
                    "analogies": [
                        {
                            "concept": "diabetes",
                            "analogy": "जैसे खेत में पानी की कमी से फसल सूख जाती है",
                            "cultural_context": "farming",
                            "effectiveness": 0.85
                        }
                    ],
                    "confidence": 0.9
                })
            }]
        }
        
        result = translator._parse_translation_response(response, "basic")
        
        assert isinstance(result, TranslatedContent)
        assert result.translated_text == "मधुमेह एक बीमारी है"
        assert len(result.cultural_analogies) == 1
        assert result.confidence == 0.9
        assert result.simplification_level == "basic"
    
    def test_parse_translation_response_with_invalid_json(self, translator):
        """Test parsing response with invalid JSON."""
        response = {
            "content": [{
                "text": "This is plain text without JSON"
            }]
        }
        
        result = translator._parse_translation_response(response, "basic")
        
        assert isinstance(result, TranslatedContent)
        assert result.translated_text == "This is plain text without JSON"
        assert len(result.cultural_analogies) == 0
        assert result.confidence == 0.7
    
    def test_parse_analogy_response_with_valid_json(self, translator):
        """Test parsing valid analogy response."""
        cultural_context = CulturalContext(
            context_type="farming",
            language="hindi"
        )
        
        response = {
            "content": [{
                "text": json.dumps({
                    "analogies": [
                        {
                            "concept": "blood pressure",
                            "analogy": "जैसे पानी के पाइप में दबाव",
                            "cultural_context": "household",
                            "effectiveness": 0.88
                        },
                        {
                            "concept": "blood pressure",
                            "analogy": "जैसे नदी में पानी का बहाव",
                            "cultural_context": "village",
                            "effectiveness": 0.82
                        }
                    ]
                })
            }]
        }
        
        result = translator._parse_analogy_response(response, "blood pressure", cultural_context)
        
        assert len(result) == 2
        assert all(isinstance(a, Analogy) for a in result)
        assert result[0].effectiveness == 0.88
    
    def test_parse_analogy_response_with_invalid_json(self, translator):
        """Test parsing analogy response with invalid JSON."""
        cultural_context = CulturalContext(
            context_type="farming",
            language="hindi"
        )
        
        response = {
            "content": [{
                "text": "Plain text without JSON"
            }]
        }
        
        result = translator._parse_analogy_response(response, "concept", cultural_context)
        
        assert len(result) == 0
    
    @pytest.mark.asyncio
    async def test_translate_medical_content_success(self, translator, mock_bedrock_client, sample_medical_content):
        """Test successful medical content translation."""
        # Mock Bedrock response
        mock_response = {
            "body": MagicMock()
        }
        mock_response["body"].read.return_value = json.dumps({
            "content": [{
                "text": json.dumps({
                    "translated_text": "टाइप 2 मधुमेह",
                    "analogies": [
                        {
                            "concept": "diabetes",
                            "analogy": "खेत में पानी की कमी",
                            "cultural_context": "farming",
                            "effectiveness": 0.85
                        }
                    ],
                    "confidence": 0.9
                })
            }]
        }).encode()
        
        mock_bedrock_client.invoke_model.return_value = mock_response
        
        # Translate
        result = translator.translate_medical_content(
            sample_medical_content,
            "hindi",
            "basic"
        )
        
        assert isinstance(result, TranslatedContent)
        assert result.translated_text == "टाइप 2 मधुमेह"
        assert len(result.cultural_analogies) == 1
        assert result.confidence == 0.9
    
    @pytest.mark.asyncio
    async def test_generate_analogies_success(self, translator, mock_bedrock_client):
        """Test successful analogy generation."""
        cultural_context = CulturalContext(
            context_type="farming",
            language="hindi"
        )
        
        # Mock Bedrock response
        mock_response = {
            "body": MagicMock()
        }
        mock_response["body"].read.return_value = json.dumps({
            "content": [{
                "text": json.dumps({
                    "analogies": [
                        {
                            "concept": "hypertension",
                            "analogy": "जैसे ट्यूबवेल में पानी का दबाव",
                            "cultural_context": "farming",
                            "effectiveness": 0.87
                        }
                    ]
                })
            }]
        }).encode()
        
        mock_bedrock_client.invoke_model.return_value = mock_response
        
        # Generate analogies
        result = translator.generate_analogies("hypertension", cultural_context)
        
        assert len(result) == 1
        assert isinstance(result[0], Analogy)
        assert result[0].concept == "hypertension"
        assert result[0].effectiveness == 0.87
    
    def test_invoke_bedrock_request_format(self, translator, mock_bedrock_client):
        """Test Bedrock request format."""
        mock_response = {
            "body": MagicMock()
        }
        mock_response["body"].read.return_value = json.dumps({
            "content": [{"text": "test response"}]
        }).encode()
        
        mock_bedrock_client.invoke_model.return_value = mock_response
        
        # Invoke
        result = translator._invoke_bedrock("test prompt")
        
        # Verify call
        mock_bedrock_client.invoke_model.assert_called_once()
        call_args = mock_bedrock_client.invoke_model.call_args
        
        assert call_args[1]["modelId"] == translator.model_id
        
        body = json.loads(call_args[1]["body"])
        assert body["anthropic_version"] == "bedrock-2023-05-31"
        assert body["max_tokens"] == 2000
        assert len(body["messages"]) == 1
        assert body["messages"][0]["role"] == "user"
        assert body["messages"][0]["content"] == "test prompt"
