# Sanskriti Liaison MCP Server

Empathetic multilingual translation service with cultural context for rural healthcare communication.

## Overview

The Sanskriti Liaison server provides contextual medical translation services that convert complex medical terminology into regional languages (Hindi, Tamil, Marathi) using culturally relevant analogies from rural life. The service maintains medical accuracy while ensuring cultural sensitivity and accessibility for patients with limited literacy.

## Features

- **Multilingual Translation**: Convert medical content to Hindi, Tamil, and Marathi
- **Rural Analogies**: Generate culturally relevant analogies from farming, household, and village contexts
- **Amazon Bedrock Integration**: Uses Claude for contextual translation with medical accuracy
- **Cultural Context**: Maintains regional sensitivity and appropriate simplification levels

## MCP Tools

### 1. translate_medical
Translate medical content into regional languages with cultural context.

**Input:**
- `diagnosis`: Medical diagnosis text
- `treatment`: Treatment information
- `instructions`: List of medical instructions
- `benefits`: Benefit information (optional)
- `target_language`: Target language (hindi, tamil, marathi)

**Output:**
- Translated text with cultural analogies
- Simplification level
- Confidence score

### 2. generate_analogies
Generate culturally relevant analogies for medical concepts.

**Input:**
- `concept`: Medical concept to explain
- `cultural_context`: Cultural context (farming, household, village)
- `language`: Target language

**Output:**
- List of analogies with effectiveness scores

### 3. synthesize_voice
Generate voice output for patient education (placeholder for Amazon Polly integration).

**Input:**
- `text`: Text to synthesize
- `language`: Target language
- `voice_profile`: Voice characteristics

**Output:**
- Audio content metadata

## Installation

```bash
cd mcp-servers/sanskriti-liaison-server
pip install -e .
```

## Configuration

Set the following environment variables:

```bash
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
```

## Usage

Run the MCP server:

```bash
python -m src.server
```

## Requirements

- Python 3.11+
- AWS credentials with Bedrock access
- MCP SDK 0.9.0+

## Testing

```bash
pytest tests/
```

## Architecture

The server uses Amazon Bedrock with Claude for:
- Contextual medical translation
- Cultural analogy generation
- Medical accuracy validation

Translation maintains ABDM compliance while ensuring accessibility for rural populations.
