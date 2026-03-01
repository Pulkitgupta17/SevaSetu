"""Amazon Bedrock translation service with cultural context."""

import json
import logging
from typing import List, Dict, Any
import boto3
from botocore.exceptions import ClientError

from .models import MedicalContent, TranslatedContent, Analogy, CulturalContext

logger = logging.getLogger(__name__)


class BedrockTranslator:
    """Handles medical translation using Amazon Bedrock with Claude."""
    
    def __init__(self, region: str = "us-east-1", model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0"):
        """Initialize Bedrock translator.
        
        Args:
            region: AWS region for Bedrock
            model_id: Bedrock model ID to use
        """
        self.bedrock_runtime = boto3.client("bedrock-runtime", region_name=region)
        self.model_id = model_id
        
    def translate_medical_content(
        self,
        content: MedicalContent,
        target_language: str,
        simplification_level: str = "basic"
    ) -> TranslatedContent:
        """Translate medical content to target language with cultural context.
        
        Args:
            content: Medical content to translate
            target_language: Target language (hindi, tamil, marathi)
            simplification_level: Level of simplification (basic, intermediate, advanced)
            
        Returns:
            TranslatedContent with translation and cultural analogies
        """
        try:
            # Build translation prompt
            prompt = self._build_translation_prompt(content, target_language, simplification_level)
            
            # Call Bedrock
            response = self._invoke_bedrock(prompt)
            
            # Parse response
            translated_content = self._parse_translation_response(response, simplification_level)
            
            return translated_content
            
        except ClientError as e:
            logger.error(f"Bedrock translation error: {e}")
            raise
        except Exception as e:
            logger.error(f"Translation error: {e}")
            raise
    
    def generate_analogies(
        self,
        concept: str,
        cultural_context: CulturalContext
    ) -> List[Analogy]:
        """Generate cultural analogies for a medical concept.
        
        Args:
            concept: Medical concept to explain
            cultural_context: Cultural context for analogies
            
        Returns:
            List of cultural analogies
        """
        try:
            # Build analogy generation prompt
            prompt = self._build_analogy_prompt(concept, cultural_context)
            
            # Call Bedrock
            response = self._invoke_bedrock(prompt)
            
            # Parse analogies
            analogies = self._parse_analogy_response(response, concept, cultural_context)
            
            return analogies
            
        except ClientError as e:
            logger.error(f"Bedrock analogy generation error: {e}")
            raise
        except Exception as e:
            logger.error(f"Analogy generation error: {e}")
            raise
    
    def _build_translation_prompt(
        self,
        content: MedicalContent,
        target_language: str,
        simplification_level: str
    ) -> str:
        """Build prompt for medical translation."""
        language_map = {
            "hindi": "Hindi (हिंदी)",
            "tamil": "Tamil (தமிழ்)",
            "marathi": "Marathi (मराठी)"
        }
        
        target_lang = language_map.get(target_language.lower(), target_language)
        
        prompt = f"""You are a medical translator specializing in rural healthcare communication in India. 
Your task is to translate medical information into {target_lang} using simple, culturally appropriate language.

Medical Content:
- Diagnosis: {content.diagnosis}
- Treatment: {content.treatment}
- Instructions: {', '.join(content.instructions)}
"""
        
        if content.benefits:
            prompt += f"- Benefits: {content.benefits}\n"
        
        prompt += f"""
Simplification Level: {simplification_level}

Requirements:
1. Translate the medical content into {target_lang}
2. Use simple, everyday language appropriate for rural populations
3. Include 2-3 cultural analogies from rural life (farming, household, village contexts)
4. Maintain medical accuracy while ensuring accessibility
5. Be empathetic and culturally sensitive

Provide your response in the following JSON format:
{{
    "translated_text": "Full translated content in {target_lang}",
    "analogies": [
        {{
            "concept": "medical concept",
            "analogy": "cultural analogy explanation",
            "cultural_context": "farming/household/village",
            "effectiveness": 0.85
        }}
    ],
    "confidence": 0.9
}}
"""
        return prompt
    
    def _build_analogy_prompt(
        self,
        concept: str,
        cultural_context: CulturalContext
    ) -> str:
        """Build prompt for analogy generation."""
        language_map = {
            "hindi": "Hindi (हिंदी)",
            "tamil": "Tamil (தமிழ்)",
            "marathi": "Marathi (मराठी)"
        }
        
        target_lang = language_map.get(cultural_context.language.lower(), cultural_context.language)
        
        prompt = f"""You are a medical educator specializing in rural healthcare communication in India.
Generate culturally relevant analogies to explain the medical concept: "{concept}"

Cultural Context: {cultural_context.context_type}
Language: {target_lang}
"""
        
        if cultural_context.region:
            prompt += f"Region: {cultural_context.region}\n"
        
        prompt += f"""
Requirements:
1. Generate 3-5 analogies using {cultural_context.context_type} context
2. Use familiar concepts from rural Indian life
3. Ensure analogies are accurate and helpful
4. Make them culturally appropriate and respectful
5. Provide analogies in {target_lang}

Provide your response in the following JSON format:
{{
    "analogies": [
        {{
            "concept": "{concept}",
            "analogy": "analogy explanation in {target_lang}",
            "cultural_context": "{cultural_context.context_type}",
            "effectiveness": 0.85
        }}
    ]
}}
"""
        return prompt
    
    def _invoke_bedrock(self, prompt: str) -> Dict[str, Any]:
        """Invoke Bedrock model with prompt.
        
        Args:
            prompt: Prompt to send to Bedrock
            
        Returns:
            Model response
        """
        # Prepare request body for Claude
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 2000,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.7,
            "top_p": 0.9
        }
        
        # Invoke model
        response = self.bedrock_runtime.invoke_model(
            modelId=self.model_id,
            body=json.dumps(request_body)
        )
        
        # Parse response
        response_body = json.loads(response["body"].read())
        
        return response_body
    
    def _parse_translation_response(
        self,
        response: Dict[str, Any],
        simplification_level: str
    ) -> TranslatedContent:
        """Parse Bedrock translation response.
        
        Args:
            response: Bedrock response
            simplification_level: Simplification level used
            
        Returns:
            TranslatedContent object
        """
        # Extract content from Claude response
        content_text = response.get("content", [{}])[0].get("text", "")
        
        # Try to parse JSON from response
        try:
            # Find JSON in response (may be wrapped in markdown)
            json_start = content_text.find("{")
            json_end = content_text.rfind("}") + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = content_text[json_start:json_end]
                parsed = json.loads(json_str)
                
                # Build analogies
                analogies = []
                for analogy_data in parsed.get("analogies", []):
                    analogies.append(Analogy(
                        concept=analogy_data.get("concept", ""),
                        analogy=analogy_data.get("analogy", ""),
                        cultural_context=analogy_data.get("cultural_context", "general"),
                        effectiveness=analogy_data.get("effectiveness", 0.8)
                    ))
                
                return TranslatedContent(
                    translated_text=parsed.get("translated_text", content_text),
                    cultural_analogies=analogies,
                    simplification_level=simplification_level,
                    confidence=parsed.get("confidence", 0.85)
                )
            else:
                # Fallback if JSON parsing fails
                return TranslatedContent(
                    translated_text=content_text,
                    cultural_analogies=[],
                    simplification_level=simplification_level,
                    confidence=0.7
                )
                
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON from Bedrock response, using raw text")
            return TranslatedContent(
                translated_text=content_text,
                cultural_analogies=[],
                simplification_level=simplification_level,
                confidence=0.7
            )
    
    def _parse_analogy_response(
        self,
        response: Dict[str, Any],
        concept: str,
        cultural_context: CulturalContext
    ) -> List[Analogy]:
        """Parse Bedrock analogy generation response.
        
        Args:
            response: Bedrock response
            concept: Medical concept
            cultural_context: Cultural context used
            
        Returns:
            List of Analogy objects
        """
        # Extract content from Claude response
        content_text = response.get("content", [{}])[0].get("text", "")
        
        # Try to parse JSON from response
        try:
            # Find JSON in response
            json_start = content_text.find("{")
            json_end = content_text.rfind("}") + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = content_text[json_start:json_end]
                parsed = json.loads(json_str)
                
                # Build analogies
                analogies = []
                for analogy_data in parsed.get("analogies", []):
                    analogies.append(Analogy(
                        concept=analogy_data.get("concept", concept),
                        analogy=analogy_data.get("analogy", ""),
                        cultural_context=analogy_data.get("cultural_context", cultural_context.context_type),
                        effectiveness=analogy_data.get("effectiveness", 0.8)
                    ))
                
                return analogies
            else:
                return []
                
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON from Bedrock analogy response")
            return []
