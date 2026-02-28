"""MCP Server implementation for Lipi-Scan Scribe."""

import asyncio
import os
from typing import Any, Dict, List, Optional

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .models import ExtractedText, ClinicalEntities, ValidationResult
from .textract_service import TextractService
from .comprehend_medical_service import ComprehendMedicalService


class LipiScanServer:
    """MCP Server for OCR and clinical entity extraction."""
    
    def __init__(self):
        """Initialize the Lipi-Scan MCP server."""
        self.server = Server("lipi-scan-server")
        self.textract_service = TextractService(
            region_name=os.getenv("AWS_REGION", "us-east-1")
        )
        self.comprehend_medical_service = ComprehendMedicalService(
            region_name=os.getenv("AWS_REGION", "us-east-1")
        )
        
        # Register tools
        self._register_tools()
    
    def _register_tools(self):
        """Register MCP tools for the server."""
        
        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            """List available tools."""
            return [
                Tool(
                    name="extract_text",
                    description="Extract text from a medical document using OCR with confidence scoring",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "document_id": {
                                "type": "string",
                                "description": "Unique document identifier"
                            },
                            "s3_bucket": {
                                "type": "string",
                                "description": "S3 bucket containing the document"
                            },
                            "s3_key": {
                                "type": "string",
                                "description": "S3 object key for the document"
                            }
                        },
                        "required": ["document_id", "s3_bucket", "s3_key"]
                    }
                ),
                Tool(
                    name="identify_entities",
                    description="Identify clinical entities (medications, diagnoses, procedures) from extracted text",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "text": {
                                "type": "string",
                                "description": "Medical text to analyze"
                            }
                        },
                        "required": ["text"]
                    }
                ),
                Tool(
                    name="validate_extraction",
                    description="Validate extracted clinical entities for completeness and accuracy",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "entities": {
                                "type": "object",
                                "description": "Clinical entities to validate"
                            }
                        },
                        "required": ["entities"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Any) -> list[TextContent]:
            """Handle tool calls."""
            
            if name == "extract_text":
                return await self._extract_text(arguments)
            elif name == "identify_entities":
                return await self._identify_entities(arguments)
            elif name == "validate_extraction":
                return await self._validate_extraction(arguments)
            else:
                raise ValueError(f"Unknown tool: {name}")
    
    async def _extract_text(self, arguments: Dict[str, Any]) -> list[TextContent]:
        """Extract text from a document using Textract.
        
        Args:
            arguments: Tool arguments containing document_id, s3_bucket, s3_key
            
        Returns:
            List containing TextContent with extraction results
        """
        document_id = arguments["document_id"]
        s3_bucket = arguments["s3_bucket"]
        s3_key = arguments["s3_key"]
        
        try:
            # Extract text using Textract
            result = await self.textract_service.extract_text_from_s3(
                bucket=s3_bucket,
                document_key=s3_key,
                document_id=document_id
            )
            
            # Format response
            response_text = f"""Text Extraction Results:
Document ID: {result.document_id}
Overall Confidence: {result.confidence:.2%}
Total Regions: {len(result.regions)}

Extracted Text:
{result.raw_text}

Region Details:
"""
            for i, region in enumerate(result.regions[:10], 1):  # Show first 10 regions
                response_text += f"\n{i}. Page {region.page} (confidence: {region.confidence:.2%}): {region.text[:100]}"
            
            if len(result.regions) > 10:
                response_text += f"\n... and {len(result.regions) - 10} more regions"
            
            return [TextContent(
                type="text",
                text=response_text
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"Error extracting text: {str(e)}"
            )]
    
    async def _identify_entities(self, arguments: Dict[str, Any]) -> list[TextContent]:
        """Identify clinical entities from text.
        
        Uses Amazon Comprehend Medical with custom Indian medical terminology support.
        
        Args:
            arguments: Tool arguments containing text
            
        Returns:
            List containing TextContent with entity identification results
        """
        text = arguments["text"]
        
        try:
            # Extract entities using Comprehend Medical
            entities = await self.comprehend_medical_service.extract_entities(text)
            
            # Format response
            response_text = f"""Clinical Entity Identification Results:
Input Text Length: {len(text)} characters

=== MEDICATIONS ===
Total: {len(entities.medications)}
"""
            for i, med in enumerate(entities.medications, 1):
                generic_info = f" (Generic: {med.generic_name})" if med.generic_name else ""
                codes = []
                if med.icd10_code:
                    codes.append(f"ICD-10: {med.icd10_code}")
                if med.snomed_code:
                    codes.append(f"SNOMED: {med.snomed_code}")
                code_info = f" [{', '.join(codes)}]" if codes else ""
                
                response_text += f"\n{i}. {med.name}{generic_info} (confidence: {med.confidence:.2%}){code_info}"
            
            response_text += f"\n\n=== DIAGNOSES ===\nTotal: {len(entities.diagnoses)}\n"
            for i, diag in enumerate(entities.diagnoses, 1):
                codes = []
                if diag.icd10_code:
                    codes.append(f"ICD-10: {diag.icd10_code}")
                if diag.snomed_code:
                    codes.append(f"SNOMED: {diag.snomed_code}")
                code_info = f" [{', '.join(codes)}]" if codes else ""
                
                response_text += f"\n{i}. {diag.name} (confidence: {diag.confidence:.2%}){code_info}"
            
            response_text += f"\n\n=== PROCEDURES ===\nTotal: {len(entities.procedures)}\n"
            for i, proc in enumerate(entities.procedures, 1):
                code_info = f" [Code: {proc.procedure_code}]" if proc.procedure_code else ""
                response_text += f"\n{i}. {proc.name} (confidence: {proc.confidence:.2%}){code_info}"
            
            response_text += f"\n\n=== DOSAGES ===\nTotal: {len(entities.dosages)}\n"
            for i, dosage in enumerate(entities.dosages, 1):
                response_text += f"\n{i}. {dosage.medication}: {dosage.amount}, {dosage.frequency} (confidence: {dosage.confidence:.2%})"
            
            response_text += f"\n\n=== INSTRUCTIONS ===\nTotal: {len(entities.instructions)}\n"
            for i, instr in enumerate(entities.instructions, 1):
                response_text += f"\n{i}. [{instr.category}] {instr.text} (confidence: {instr.confidence:.2%})"
            
            response_text += "\n\nNote: Entity extraction includes support for Indian medical terminology and drug names."
            
            return [TextContent(
                type="text",
                text=response_text
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"Error identifying entities: {str(e)}"
            )]
    
    async def _validate_extraction(self, arguments: Dict[str, Any]) -> list[TextContent]:
        """Validate extracted clinical entities.
        
        Validates completeness, confidence thresholds, and data quality.
        
        Args:
            arguments: Tool arguments containing entities
            
        Returns:
            List containing TextContent with validation results
        """
        entities_dict = arguments["entities"]
        
        try:
            # Parse entities from dictionary
            entities = ClinicalEntities(**entities_dict)
            
            # Perform validation
            validation_result = self._validate_entities(entities)
            
            # Format response
            status = "✓ VALID" if validation_result.is_valid else "✗ INVALID"
            response_text = f"""Entity Validation Results:
Status: {status}
Overall Confidence: {validation_result.confidence_score:.2%}

=== SUMMARY ===
Medications: {len(entities.medications)}
Diagnoses: {len(entities.diagnoses)}
Procedures: {len(entities.procedures)}
Dosages: {len(entities.dosages)}
Instructions: {len(entities.instructions)}
"""
            
            if validation_result.errors:
                response_text += f"\n=== ERRORS ({len(validation_result.errors)}) ===\n"
                for i, error in enumerate(validation_result.errors, 1):
                    response_text += f"\n{i}. {error}"
            
            if validation_result.warnings:
                response_text += f"\n\n=== WARNINGS ({len(validation_result.warnings)}) ===\n"
                for i, warning in enumerate(validation_result.warnings, 1):
                    response_text += f"\n{i}. {warning}"
            
            if validation_result.is_valid and not validation_result.warnings:
                response_text += "\n\nAll entities passed validation checks."
            
            return [TextContent(
                type="text",
                text=response_text
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"Error validating entities: {str(e)}"
            )]
    
    def _validate_entities(self, entities: ClinicalEntities) -> ValidationResult:
        """Validate clinical entities for completeness and quality.
        
        Args:
            entities: ClinicalEntities to validate
            
        Returns:
            ValidationResult with validation status and messages
        """
        errors: List[str] = []
        warnings: List[str] = []
        confidence_scores: List[float] = []
        
        # Minimum confidence threshold
        MIN_CONFIDENCE = 0.5
        RECOMMENDED_CONFIDENCE = 0.7
        
        # Validate medications
        for i, med in enumerate(entities.medications, 1):
            confidence_scores.append(med.confidence)
            
            if med.confidence < MIN_CONFIDENCE:
                errors.append(
                    f"Medication '{med.name}' has low confidence ({med.confidence:.2%})"
                )
            elif med.confidence < RECOMMENDED_CONFIDENCE:
                warnings.append(
                    f"Medication '{med.name}' has moderate confidence ({med.confidence:.2%})"
                )
            
            if not med.name or len(med.name.strip()) < 2:
                errors.append(f"Medication {i} has invalid name")
        
        # Validate diagnoses
        for i, diag in enumerate(entities.diagnoses, 1):
            confidence_scores.append(diag.confidence)
            
            if diag.confidence < MIN_CONFIDENCE:
                errors.append(
                    f"Diagnosis '{diag.name}' has low confidence ({diag.confidence:.2%})"
                )
            elif diag.confidence < RECOMMENDED_CONFIDENCE:
                warnings.append(
                    f"Diagnosis '{diag.name}' has moderate confidence ({diag.confidence:.2%})"
                )
            
            if not diag.name or len(diag.name.strip()) < 2:
                errors.append(f"Diagnosis {i} has invalid name")
        
        # Validate procedures
        for i, proc in enumerate(entities.procedures, 1):
            confidence_scores.append(proc.confidence)
            
            if proc.confidence < MIN_CONFIDENCE:
                errors.append(
                    f"Procedure '{proc.name}' has low confidence ({proc.confidence:.2%})"
                )
            elif proc.confidence < RECOMMENDED_CONFIDENCE:
                warnings.append(
                    f"Procedure '{proc.name}' has moderate confidence ({proc.confidence:.2%})"
                )
        
        # Validate dosages
        for i, dosage in enumerate(entities.dosages, 1):
            confidence_scores.append(dosage.confidence)
            
            if not dosage.medication:
                errors.append(f"Dosage {i} missing medication reference")
            
            if dosage.confidence < MIN_CONFIDENCE:
                warnings.append(
                    f"Dosage for '{dosage.medication}' has low confidence ({dosage.confidence:.2%})"
                )
        
        # Validate instructions
        for i, instr in enumerate(entities.instructions, 1):
            confidence_scores.append(instr.confidence)
            
            if not instr.text or len(instr.text.strip()) < 3:
                errors.append(f"Instruction {i} has invalid text")
        
        # Check for completeness
        if not entities.medications and not entities.diagnoses and not entities.procedures:
            warnings.append(
                "No clinical entities extracted. Document may not contain medical information."
            )
        
        # Check for orphaned dosages
        medication_names = {med.name.lower() for med in entities.medications}
        for dosage in entities.dosages:
            if dosage.medication.lower() not in medication_names:
                warnings.append(
                    f"Dosage references unknown medication: {dosage.medication}"
                )
        
        # Calculate overall confidence
        overall_confidence = (
            sum(confidence_scores) / len(confidence_scores)
            if confidence_scores else 0.0
        )
        
        # Determine validity
        is_valid = len(errors) == 0
        
        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            confidence_score=overall_confidence
        )
    
    async def run(self):
        """Run the MCP server."""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )


async def main():
    """Main entry point for the MCP server."""
    server = LipiScanServer()
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())
