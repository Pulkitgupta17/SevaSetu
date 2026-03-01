"""Data models for Sanskriti Liaison MCP Server."""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class MedicalContent(BaseModel):
    """Medical content to be translated."""
    
    diagnosis: str = Field(description="Medical diagnosis text")
    treatment: str = Field(description="Treatment information")
    instructions: List[str] = Field(default_factory=list, description="Medical instructions")
    benefits: Optional[str] = Field(None, description="Benefit information")


class Analogy(BaseModel):
    """Cultural analogy for medical concept."""
    
    concept: str = Field(description="Medical concept being explained")
    analogy: str = Field(description="Cultural analogy explanation")
    cultural_context: str = Field(description="Cultural context (farming, household, village)")
    effectiveness: float = Field(ge=0.0, le=1.0, description="Effectiveness score")


class TranslatedContent(BaseModel):
    """Result of medical translation with cultural context."""
    
    translated_text: str = Field(description="Translated medical content")
    cultural_analogies: List[Analogy] = Field(default_factory=list, description="Cultural analogies")
    simplification_level: Literal["basic", "intermediate", "advanced"] = Field(
        description="Level of simplification applied"
    )
    confidence: float = Field(ge=0.0, le=1.0, description="Translation confidence score")


class CulturalContext(BaseModel):
    """Cultural context for analogy generation."""
    
    context_type: Literal["farming", "household", "village"] = Field(
        description="Type of cultural context"
    )
    region: Optional[str] = Field(None, description="Specific region if applicable")
    language: str = Field(description="Target language")


class VoiceProfile(BaseModel):
    """Voice synthesis profile."""
    
    voice_id: str = Field(description="Amazon Polly voice ID")
    speaking_rate: float = Field(default=1.0, ge=0.5, le=2.0, description="Speaking rate")
    pitch: float = Field(default=1.0, ge=0.5, le=2.0, description="Voice pitch")
    volume: float = Field(default=1.0, ge=0.0, le=1.0, description="Volume level")


class AudioContent(BaseModel):
    """Voice synthesis result."""
    
    audio_url: Optional[str] = Field(None, description="URL to audio file")
    duration_seconds: float = Field(description="Audio duration in seconds")
    format: str = Field(default="mp3", description="Audio format")
    language: str = Field(description="Audio language")
    text: str = Field(description="Original text")
