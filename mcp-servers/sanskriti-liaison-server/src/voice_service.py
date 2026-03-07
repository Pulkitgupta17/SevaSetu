"""Amazon Polly voice synthesis service."""

import logging
import os
import uuid
from typing import Optional
import boto3
from botocore.exceptions import ClientError

from .models import VoiceProfile, AudioContent

logger = logging.getLogger(__name__)


class VoiceService:
    """Handles voice synthesis using Amazon Polly."""
    
    # Voice ID and language code mappings
    VOICE_MAPPINGS = {
        "hindi": ("Kajal", "hi-IN"),
        "hi":    ("Kajal", "hi-IN"),
        "tamil": ("Kajal", "hi-IN"),
        "marathi": ("Kajal", "hi-IN"),
        "english": ("Kajal", "en-IN"),
        "en":    ("Kajal", "en-IN"),
    }
    
    def __init__(self, region: str = "us-east-1"):
        """Initialize voice service.
        
        Args:
            region: AWS region for Polly and S3
        """
        self.polly_client = boto3.client("polly", region_name=region)
        self.s3_client = boto3.client("s3", region_name=region)
        self.region = region
        self.audio_bucket = os.getenv("S3_AUDIO_BUCKET", "")
        
    def get_default_voice(self, language: str) -> str:
        voice_id, _ = self.VOICE_MAPPINGS.get(language.lower(), ("Kajal", "hi-IN"))
        return voice_id
    
    def synthesize_speech(
        self,
        text: str,
        language: str,
        voice_profile: Optional[VoiceProfile] = None
    ) -> AudioContent:
        """Synthesize voice from text.
        
        Args:
            text: Text to synthesize
            language: Target language
            voice_profile: Optional voice profile for customization
            
        Returns:
            AudioContent with synthesis metadata
        """
        try:
            # Get voice ID and language code
            voice_id, lang_code = self._get_voice_id(language, voice_profile)
            
            # Prepare synthesis parameters
            synthesis_params = {
                "Text": text,
                "OutputFormat": "mp3",
                "VoiceId": voice_id,
                "LanguageCode": lang_code,
                "Engine": "neural"
            }
            
            # Apply voice profile settings if provided
            if voice_profile:
                # Polly uses SSML for rate and pitch control
                ssml_text = self._apply_voice_profile(text, voice_profile)
                synthesis_params["Text"] = ssml_text
                synthesis_params["TextType"] = "ssml"
            
            # Synthesize speech — try neural engine first, fall back to standard
            try:
                response = self.polly_client.synthesize_speech(**synthesis_params)
            except ClientError as polly_err:
                err_code = polly_err.response["Error"]["Code"]
                if err_code in ("EngineNotSupportedException", "InvalidSsmlException"):
                    logger.warning(f"Neural engine failed ({err_code}), retrying with standard engine")
                    synthesis_params["Engine"] = "standard"
                    # Standard engine doesn't support SSML prosody on all voices; strip SSML
                    synthesis_params["Text"] = text
                    synthesis_params.pop("TextType", None)
                    response = self.polly_client.synthesize_speech(**synthesis_params)
                else:
                    raise
            
            # Read audio stream
            audio_bytes = response["AudioStream"].read()
            
            # Calculate approximate duration (rough estimate)
            # Average speaking rate is ~150 words per minute
            word_count = len(text.split())
            duration = (word_count / 150) * 60
            
            # Upload to S3 and generate a presigned URL
            audio_url = self._upload_audio_to_s3(audio_bytes)
            
            return AudioContent(
                audio_url=audio_url,
                duration_seconds=duration,
                format="mp3",
                language=language,
                text=text
            )
            
        except ClientError as e:
            logger.error(f"Polly synthesis error: {e}")
            raise
        except Exception as e:
            logger.error(f"Voice synthesis error: {e}")
            raise
    
    def _upload_audio_to_s3(self, audio_bytes: bytes) -> Optional[str]:
        """Upload Polly audio bytes to S3 and return a presigned URL.
        
        Args:
            audio_bytes: MP3 audio bytes from Polly
            
        Returns:
            Presigned URL (valid for 1 hour) or None if no bucket configured
        """
        if not self.audio_bucket:
            logger.warning("S3_AUDIO_BUCKET not set — audio will not be stored")
            return None
        
        key = f"audio/{uuid.uuid4()}.mp3"
        try:
            self.s3_client.put_object(
                Bucket=self.audio_bucket,
                Key=key,
                Body=audio_bytes,
                ContentType="audio/mpeg",
            )
            url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.audio_bucket, "Key": key},
                ExpiresIn=3600,
            )
            return url
        except ClientError as e:
            logger.error(f"Failed to upload audio to S3: {e}")
            return None

    def _get_voice_id(self, language: str, voice_profile) -> tuple:
        if voice_profile and voice_profile.voice_id:
            _, lang_code = self.VOICE_MAPPINGS.get(language.lower(), ("Kajal", "hi-IN"))
            return voice_profile.voice_id, lang_code
        return self.VOICE_MAPPINGS.get(language.lower(), ("Kajal", "hi-IN"))
    
    def _apply_voice_profile(self, text: str, voice_profile: VoiceProfile) -> str:
        """Apply voice profile settings using SSML.
        
        Args:
            text: Original text
            voice_profile: Voice profile with settings
            
        Returns:
            SSML formatted text
        """
        # Convert rate (1.0 = 100%)
        rate_percent = int(voice_profile.speaking_rate * 100)
        
        # Convert pitch (1.0 = +0%)
        pitch_change = int((voice_profile.speaking_rate - 1.0) * 50)
        pitch_str = f"+{pitch_change}%" if pitch_change >= 0 else f"{pitch_change}%"
        
        # Convert volume (1.0 = medium)
        volume_map = {
            (0.0, 0.3): "x-soft",
            (0.3, 0.5): "soft",
            (0.5, 0.7): "medium",
            (0.7, 0.9): "loud",
            (0.9, 1.1): "x-loud"
        }
        
        volume = "medium"
        for (low, high), vol in volume_map.items():
            if low <= voice_profile.volume < high:
                volume = vol
                break
        
        # Build SSML
        ssml = f"""<speak>
    <prosody rate="{rate_percent}%" pitch="{pitch_str}" volume="{volume}">
        {text}
    </prosody>
</speak>"""
        
        return ssml
