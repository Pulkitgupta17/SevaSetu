"""Sanskriti Liaison MCP Server - Empathetic multilingual translation."""

import os
import logging
from typing import Any, Dict, List
from mcp.server import Server
from mcp.types import Tool, TextContent
import json

from .models import (
    MedicalContent,
    TranslatedContent,
    CulturalContext,
    VoiceProfile,
    AudioContent
)
from .bedrock_translator import BedrockTranslator
from .voice_service import VoiceService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize MCP server
app = Server("sanskriti-liaison-server")

# Initialize services
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
translator = BedrockTranslator(region=AWS_REGION)
voice_service = VoiceService(region=AWS_REGION)


@app.list_tools()
async def list_tools() -> List[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="translate_medical",
            description="Translate medical content to regional Indian languages with cultural analogies",
            inputSchema={
                "type": "object",
                "properties": {
                    "diagnosis": {
                        "type": "string",
                        "description": "Medical diagnosis text"
                    },
                    "treatment": {
                        "type": "string",
                        "description": "Treatment information"
                    },
                    "instructions": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Medical instructions"
                    },
                    "benefits": {
                        "type": "string",
                        "description": "Benefit information (optional)"
                    },
                    "target_language": {
                        "type": "string",
                        "enum": ["hindi", "tamil", "marathi"],
                        "description": "Target language for translation"
                    },
                    "simplification_level": {
                        "type": "string",
                        "enum": ["basic", "intermediate", "advanced"],
                        "default": "basic",
                        "description": "Level of language simplification"
                    }
                },
                "required": ["diagnosis", "treatment", "target_language"]
            }
        ),
        Tool(
            name="generate_analogies",
            description="Generate cultural analogies for medical concepts using rural contexts",
            inputSchema={
                "type": "object",
                "properties": {
                    "concept": {
                        "type": "string",
                        "description": "Medical concept to explain"
                    },
                    "context_type": {
                        "type": "string",
                        "enum": ["farming", "household", "village"],
                        "description": "Type of cultural context"
                    },
                    "language": {
                        "type": "string",
                        "enum": ["hindi", "tamil", "marathi"],
                        "description": "Target language"
                    },
                    "region": {
                        "type": "string",
                        "description": "Specific region (optional)"
                    }
                },
                "required": ["concept", "context_type", "language"]
            }
        ),
        Tool(
            name="synthesize_voice",
            description="Generate voice audio from text in Indian languages with empathetic tone",
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "Text to convert to speech"
                    },
                    "language": {
                        "type": "string",
                        "enum": ["hindi", "tamil", "marathi", "english"],
                        "description": "Audio language"
                    },
                    "voice_id": {
                        "type": "string",
                        "description": "Amazon Polly voice ID (optional, auto-selected if not provided)"
                    },
                    "speaking_rate": {
                        "type": "number",
                        "minimum": 0.5,
                        "maximum": 2.0,
                        "default": 1.0,
                        "description": "Speaking rate"
                    }
                },
                "required": ["text", "language"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle tool calls."""
    try:
        if name == "translate_medical":
            return await handle_translate_medical(arguments)
        elif name == "generate_analogies":
            return await handle_generate_analogies(arguments)
        elif name == "synthesize_voice":
            return await handle_synthesize_voice(arguments)
        else:
            raise ValueError(f"Unknown tool: {name}")
    except Exception as e:
        logger.error(f"Error handling tool {name}: {e}")
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


async def handle_translate_medical(arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle medical translation requests."""
    # Extract arguments
    content = MedicalContent(
        diagnosis=arguments["diagnosis"],
        treatment=arguments["treatment"],
        instructions=arguments.get("instructions", []),
        benefits=arguments.get("benefits")
    )
    target_language = arguments["target_language"]
    simplification_level = arguments.get("simplification_level", "basic")
    
    # Translate content
    logger.info(f"Translating medical content to {target_language}")
    translated = translator.translate_medical_content(
        content,
        target_language,
        simplification_level
    )
    
    # Format response
    response = f"""=== MEDICAL TRANSLATION ===
Language: {target_language.upper()}
Simplification Level: {simplification_level}
Confidence: {translated.confidence:.2%}

TRANSLATED CONTENT:
{translated.translated_text}

"""
    
    if translated.cultural_analogies:
        response += "CULTURAL ANALOGIES:\n"
        for i, analogy in enumerate(translated.cultural_analogies, 1):
            response += f"\n{i}. {analogy.concept}\n"
            response += f"   Context: {analogy.cultural_context}\n"
            response += f"   Analogy: {analogy.analogy}\n"
            response += f"   Effectiveness: {analogy.effectiveness:.2%}\n"
    
    response += "\n=== DISCLAIMER ===\n"
    response += "This is educational content. Please consult qualified healthcare professionals for medical advice.\n"
    
    return [TextContent(type="text", text=response)]


async def handle_generate_analogies(arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle analogy generation requests."""
    # Extract arguments
    concept = arguments["concept"]
    cultural_context = CulturalContext(
        context_type=arguments["context_type"],
        language=arguments["language"],
        region=arguments.get("region")
    )
    
    # Generate analogies
    logger.info(f"Generating analogies for concept: {concept}")
    analogies = translator.generate_analogies(concept, cultural_context)
    
    # Format response
    response = f"""=== CULTURAL ANALOGIES ===
Concept: {concept}
Context: {cultural_context.context_type}
Language: {cultural_context.language.upper()}

"""
    
    if analogies:
        for i, analogy in enumerate(analogies, 1):
            response += f"\n{i}. {analogy.analogy}\n"
            response += f"   Effectiveness: {analogy.effectiveness:.2%}\n"
    else:
        response += "No analogies generated. Please try a different concept or context.\n"
    
    return [TextContent(type="text", text=response)]


async def handle_synthesize_voice(arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle voice synthesis requests."""
    # Extract arguments
    text = arguments["text"]
    language = arguments["language"]
    voice_id = arguments.get("voice_id")
    speaking_rate = arguments.get("speaking_rate", 1.0)
    
    # Create voice profile
    if not voice_id:
        voice_id = voice_service.get_default_voice(language)
    
    voice_profile = VoiceProfile(
        voice_id=voice_id,
        speaking_rate=speaking_rate
    )
    
    # Synthesize voice
    logger.info(f"Synthesizing voice in {language}")
    audio = voice_service.synthesize_speech(text, language, voice_profile)
    
    # Format response
    response = f"""=== VOICE SYNTHESIS ===
Language: {language.upper()}
Voice: {voice_profile.voice_id}
Duration: {audio.duration_seconds:.1f} seconds
Format: {audio.format}

"""
    
    if audio.audio_url:
        response += f"Audio URL: {audio.audio_url}\n"
    else:
        response += "Audio generated successfully (no URL available in mock mode)\n"
    
    response += f"\nOriginal Text:\n{text}\n"
    
    return [TextContent(type="text", text=response)]


def main():
    """Run the MCP server."""
    import asyncio
    from mcp.server.stdio import stdio_server
    
    async def run():
        async with stdio_server() as (read_stream, write_stream):
            await app.run(
                read_stream,
                write_stream,
                app.create_initialization_options()
            )
    
    asyncio.run(run())


if __name__ == "__main__":
    main()
