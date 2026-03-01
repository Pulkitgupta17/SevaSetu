"""Unit tests for voice synthesis service."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from src.models import VoiceProfile, AudioContent
from src.voice_service import VoiceService


class TestVoiceService:
    """Tests for VoiceService."""
    
    @pytest.fixture
    def mock_polly_client(self):
        """Create mock Polly client."""
        with patch('boto3.client') as mock_client:
            mock_polly = MagicMock()
            mock_client.return_value = mock_polly
            yield mock_polly
    
    @pytest.fixture
    def voice_service(self, mock_polly_client):
        """Create VoiceService instance with mocked client."""
        return VoiceService()
    
    def test_get_default_voice_hindi(self, voice_service):
        """Test getting default voice for Hindi."""
        voice_id = voice_service.get_default_voice("hindi")
        assert voice_id == "Kajal"
    
    def test_get_default_voice_tamil(self, voice_service):
        """Test getting default voice for Tamil."""
        voice_id = voice_service.get_default_voice("tamil")
        assert voice_id == "Kajal"
    
    def test_get_default_voice_marathi(self, voice_service):
        """Test getting default voice for Marathi."""
        voice_id = voice_service.get_default_voice("marathi")
        assert voice_id == "Kajal"
    
    def test_get_default_voice_english(self, voice_service):
        """Test getting default voice for English."""
        voice_id = voice_service.get_default_voice("english")
        assert voice_id == "Kajal"
    
    def test_get_default_voice_unknown_language(self, voice_service):
        """Test getting default voice for unknown language."""
        voice_id = voice_service.get_default_voice("unknown")
        assert voice_id == "Kajal"  # Falls back to Kajal
    
    def test_synthesize_speech_basic(self, voice_service, mock_polly_client):
        """Test basic speech synthesis."""
        # Mock Polly response
        mock_response = {
            "AudioStream": MagicMock()
        }
        mock_polly_client.synthesize_speech.return_value = mock_response
        
        # Synthesize
        result = voice_service.synthesize_speech(
            "Hello, this is a test",
            "hindi"
        )
        
        # Verify
        assert isinstance(result, AudioContent)
        assert result.language == "hindi"
        assert result.format == "mp3"
        assert result.text == "Hello, this is a test"
        assert result.duration_seconds > 0
        
        # Verify Polly was called correctly
        mock_polly_client.synthesize_speech.assert_called_once()
        call_args = mock_polly_client.synthesize_speech.call_args[1]
        assert call_args["Text"] == "Hello, this is a test"
        assert call_args["VoiceId"] == "Kajal"
        assert call_args["OutputFormat"] == "mp3"
        assert call_args["Engine"] == "neural"
    
    def test_synthesize_speech_with_voice_profile(self, voice_service, mock_polly_client):
        """Test speech synthesis with custom voice profile."""
        # Mock Polly response
        mock_response = {
            "AudioStream": MagicMock()
        }
        mock_polly_client.synthesize_speech.return_value = mock_response
        
        # Create voice profile
        voice_profile = VoiceProfile(
            voice_id="Aditi",
            speaking_rate=1.2,
            pitch=1.1,
            volume=0.8
        )
        
        # Synthesize
        result = voice_service.synthesize_speech(
            "Test with profile",
            "hindi",
            voice_profile
        )
        
        # Verify
        assert isinstance(result, AudioContent)
        
        # Verify SSML was used
        call_args = mock_polly_client.synthesize_speech.call_args[1]
        assert call_args["TextType"] == "ssml"
        assert "<speak>" in call_args["Text"]
        assert "<prosody" in call_args["Text"]
        assert "Test with profile" in call_args["Text"]
    
    def test_apply_voice_profile_ssml(self, voice_service):
        """Test SSML generation from voice profile."""
        voice_profile = VoiceProfile(
            voice_id="Kajal",
            speaking_rate=1.5,
            pitch=1.2,
            volume=0.9
        )
        
        ssml = voice_service._apply_voice_profile("Test text", voice_profile)
        
        assert "<speak>" in ssml
        assert "</speak>" in ssml
        assert "<prosody" in ssml
        assert "rate=" in ssml
        assert "pitch=" in ssml
        assert "volume=" in ssml
        assert "Test text" in ssml
    
    def test_apply_voice_profile_rate_conversion(self, voice_service):
        """Test speaking rate conversion to percentage."""
        voice_profile = VoiceProfile(
            voice_id="Kajal",
            speaking_rate=1.5,  # 150%
            pitch=1.0,
            volume=0.5
        )
        
        ssml = voice_service._apply_voice_profile("Test", voice_profile)
        
        assert 'rate="150%"' in ssml
    
    def test_apply_voice_profile_volume_mapping(self, voice_service):
        """Test volume level mapping."""
        # Test soft volume
        voice_profile_soft = VoiceProfile(
            voice_id="Kajal",
            speaking_rate=1.0,
            pitch=1.0,
            volume=0.4  # Should map to "soft"
        )
        
        ssml_soft = voice_service._apply_voice_profile("Test", voice_profile_soft)
        assert 'volume="soft"' in ssml_soft
        
        # Test loud volume
        voice_profile_loud = VoiceProfile(
            voice_id="Kajal",
            speaking_rate=1.0,
            pitch=1.0,
            volume=0.8  # Should map to "loud"
        )
        
        ssml_loud = voice_service._apply_voice_profile("Test", voice_profile_loud)
        assert 'volume="loud"' in ssml_loud
    
    def test_get_voice_id_with_profile(self, voice_service):
        """Test getting voice ID when profile is provided."""
        voice_profile = VoiceProfile(
            voice_id="Aditi",
            speaking_rate=1.0,
            pitch=1.0,
            volume=1.0
        )
        
        voice_id = voice_service._get_voice_id("hindi", voice_profile)
        assert voice_id == "Aditi"
    
    def test_get_voice_id_without_profile(self, voice_service):
        """Test getting voice ID without profile."""
        voice_id = voice_service._get_voice_id("hindi", None)
        assert voice_id == "Kajal"
    
    def test_duration_calculation(self, voice_service, mock_polly_client):
        """Test audio duration calculation."""
        # Mock Polly response
        mock_response = {
            "AudioStream": MagicMock()
        }
        mock_polly_client.synthesize_speech.return_value = mock_response
        
        # Text with 150 words (should be ~60 seconds at 150 wpm)
        text = " ".join(["word"] * 150)
        
        result = voice_service.synthesize_speech(text, "hindi")
        
        # Duration should be approximately 60 seconds
        assert 55 <= result.duration_seconds <= 65
    
    def test_synthesize_speech_different_languages(self, voice_service, mock_polly_client):
        """Test synthesis with different languages."""
        # Mock Polly response
        mock_response = {
            "AudioStream": MagicMock()
        }
        mock_polly_client.synthesize_speech.return_value = mock_response
        
        languages = ["hindi", "tamil", "marathi", "english"]
        
        for lang in languages:
            result = voice_service.synthesize_speech(f"Test in {lang}", lang)
            assert result.language == lang
            assert result.format == "mp3"
    
    def test_synthesize_speech_empty_text(self, voice_service, mock_polly_client):
        """Test synthesis with empty text."""
        # Mock Polly response
        mock_response = {
            "AudioStream": MagicMock()
        }
        mock_polly_client.synthesize_speech.return_value = mock_response
        
        result = voice_service.synthesize_speech("", "hindi")
        
        assert result.duration_seconds == 0.0  # No words = 0 duration
    
    def test_voice_profile_validation(self):
        """Test voice profile parameter validation."""
        # Valid profile
        valid_profile = VoiceProfile(
            voice_id="Kajal",
            speaking_rate=1.0,
            pitch=1.0,
            volume=0.5
        )
        assert valid_profile.speaking_rate == 1.0
        
        # Test boundary values
        boundary_profile = VoiceProfile(
            voice_id="Kajal",
            speaking_rate=0.5,  # Minimum
            pitch=2.0,  # Maximum
            volume=0.0  # Minimum
        )
        assert boundary_profile.speaking_rate == 0.5
        assert boundary_profile.pitch == 2.0
        assert boundary_profile.volume == 0.0
