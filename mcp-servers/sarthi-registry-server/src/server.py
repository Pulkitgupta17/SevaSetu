"""MCP Server implementation for Scheme Sarthi."""

import asyncio
import os
from typing import Any, Dict

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .models import MedicalCodes, BenefitMatches
from .opensearch_service import OpenSearchService
from .benefit_matcher import BenefitMatcher
from .eligibility_validator import EligibilityValidator
from .data_source_verifier import DataSourceVerifier


class SarthiRegistryServer:
    """MCP Server for PM-JAY benefit registry search and matching."""
    
    def __init__(self):
        """Initialize the Scheme Sarthi MCP server."""
        self.server = Server("sarthi-registry-server")
        
        # Initialize services
        self.opensearch_service = OpenSearchService(
            region_name=os.getenv("AWS_REGION", "us-east-1"),
            index_name=os.getenv("OPENSEARCH_INDEX", "pmjay-benefits")
        )
        self.data_verifier = DataSourceVerifier()
        self.benefit_matcher = BenefitMatcher(
            self.opensearch_service,
            self.data_verifier
        )
        self.eligibility_validator = EligibilityValidator()
        
        # Register tools
        self._register_tools()
    
    def _register_tools(self):
        """Register MCP tools for the server."""
        
        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            """List available tools."""
            return [
                Tool(
                    name="search_benefits",
                    description="Search for PM-JAY benefits matching medical codes (ICD-10, SNOMED, procedure codes)",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "icd10_codes": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of ICD-10 diagnosis codes"
                            },
                            "snomed_codes": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of SNOMED clinical codes"
                            },
                            "procedure_codes": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of procedure codes"
                            }
                        },
                        "required": []
                    }
                ),
                Tool(
                    name="validate_eligibility",
                    description="Validate patient eligibility for PM-JAY benefits",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "patient_id": {
                                "type": "string",
                                "description": "Patient identifier (ABHA ID)"
                            },
                            "benefits": {
                                "type": "object",
                                "description": "Benefit matches to validate (from search_benefits)"
                            },
                            "patient_data": {
                                "type": "object",
                                "description": "Optional patient demographic and clinical data"
                            }
                        },
                        "required": ["patient_id", "benefits"]
                    }
                ),
                Tool(
                    name="get_similar_procedures",
                    description="Find similar covered procedures when no direct match exists",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "procedure": {
                                "type": "string",
                                "description": "Procedure name to find alternatives for"
                            }
                        },
                        "required": ["procedure"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Dict[str, Any]) -> list[TextContent]:
            """Handle tool calls."""
            
            if name == "search_benefits":
                return await self._handle_search_benefits(arguments)
            elif name == "validate_eligibility":
                return await self._handle_validate_eligibility(arguments)
            elif name == "get_similar_procedures":
                return await self._handle_get_similar_procedures(arguments)
            else:
                raise ValueError(f"Unknown tool: {name}")
    
    async def _handle_search_benefits(self, arguments: Dict[str, Any]) -> list[TextContent]:
        """Handle search_benefits tool call."""
        # Parse medical codes
        codes = MedicalCodes(
            icd10_codes=arguments.get("icd10_codes", []),
            snomed_codes=arguments.get("snomed_codes", []),
            procedure_codes=arguments.get("procedure_codes", [])
        )
        
        # Search for benefits
        matches = await self.benefit_matcher.search_benefits(codes)
        
        # Get verification report
        verification_report = self.benefit_matcher.get_verification_report(matches)
        
        # Format response
        response = self._format_benefit_matches(codes, matches)
        
        # Add verification metadata
        response_with_verification = self.data_verifier.add_verification_metadata(
            response,
            verification_report
        )
        
        return [TextContent(type="text", text=response_with_verification)]
    
    async def _handle_validate_eligibility(self, arguments: Dict[str, Any]) -> list[TextContent]:
        """Handle validate_eligibility tool call."""
        patient_id = arguments["patient_id"]
        benefits_data = arguments["benefits"]
        patient_data = arguments.get("patient_data")
        
        # Parse benefit matches
        benefits = BenefitMatches(**benefits_data)
        
        # Validate eligibility
        result = await self.eligibility_validator.validate_eligibility(
            patient_id,
            benefits,
            patient_data
        )
        
        # Format response
        response = self._format_eligibility_result(result)
        
        return [TextContent(type="text", text=response)]
    
    async def _handle_get_similar_procedures(self, arguments: Dict[str, Any]) -> list[TextContent]:
        """Handle get_similar_procedures tool call."""
        procedure = arguments["procedure"]
        
        # Search for similar procedures
        alternatives = await self.benefit_matcher.get_similar_procedures(procedure)
        
        # Get verification report
        verification_report = self.benefit_matcher.get_alternatives_verification_report(
            alternatives
        )
        
        # Format response
        response = self._format_alternative_procedures(alternatives)
        
        # Add verification metadata
        response_with_verification = self.data_verifier.add_verification_metadata(
            response,
            verification_report
        )
        
        return [TextContent(type="text", text=response_with_verification)]
    
    def _format_benefit_matches(self, codes: MedicalCodes, matches: BenefitMatches) -> str:
        """Format benefit matches for display."""
        lines = ["Benefit Search Results:"]
        
        # Query summary
        code_counts = []
        if codes.icd10_codes:
            code_counts.append(f"{len(codes.icd10_codes)} ICD-10 codes")
        if codes.snomed_codes:
            code_counts.append(f"{len(codes.snomed_codes)} SNOMED codes")
        if codes.procedure_codes:
            code_counts.append(f"{len(codes.procedure_codes)} procedure codes")
        
        lines.append(f"Query: {', '.join(code_counts)}")
        lines.append("")
        
        # Direct matches
        lines.append(f"=== DIRECT MATCHES ({len(matches.direct_matches)}) ===")
        for i, benefit in enumerate(matches.direct_matches, 1):
            lines.append(f"{i}. {benefit.procedure_name}")
            lines.append(f"   Package Code: {benefit.package_code}")
            lines.append(f"   Package Rate: ₹{benefit.package_rate:,.0f}")
            lines.append(f"   Pre-auth Required: {'Yes' if benefit.pre_auth_required else 'No'}")
            lines.append(f"   Hospital Tier: {benefit.hospital_tier.title()}")
            lines.append(f"   Specialty: {benefit.specialty}")
            if benefit.eligibility_criteria:
                lines.append(f"   Eligibility: {', '.join(benefit.eligibility_criteria[:2])}")
            lines.append("")
        
        # Related benefits
        if matches.related_benefits:
            lines.append(f"=== RELATED BENEFITS ({len(matches.related_benefits)}) ===")
            for i, benefit in enumerate(matches.related_benefits[:5], 1):
                lines.append(f"{i}. {benefit.procedure_name}")
                lines.append(f"   Package Code: {benefit.package_code}")
                lines.append(f"   Package Rate: ₹{benefit.package_rate:,.0f}")
                lines.append(f"   Hospital Tier: {benefit.hospital_tier.title()}")
                lines.append("")
        
        # Summary
        lines.append(f"Total Coverage: ₹{matches.total_coverage:,.0f}")
        
        if matches.eligibility_requirements:
            lines.append(f"Common Eligibility Requirements:")
            for req in matches.eligibility_requirements:
                lines.append(f"  - {req}")
        
        return "\n".join(lines)
    
    def _format_eligibility_result(self, result) -> str:
        """Format eligibility result for display."""
        lines = ["Eligibility Validation Results:"]
        lines.append(f"Patient ID: {result.patient_id}")
        lines.append("")
        
        # Eligible benefits
        if result.eligible_benefits:
            lines.append(f"=== ELIGIBLE BENEFITS ({len(result.eligible_benefits)}) ===")
            for i, benefit in enumerate(result.eligible_benefits, 1):
                lines.append(f"{i}. {benefit.procedure_name}")
                lines.append(f"   Status: ✓ ELIGIBLE")
                lines.append(f"   Coverage: ₹{benefit.package_rate:,.0f}")
                lines.append(f"   Package Code: {benefit.package_code}")
                lines.append("")
        
        # Ineligible benefits
        if result.ineligible_benefits:
            lines.append(f"=== INELIGIBLE BENEFITS ({len(result.ineligible_benefits)}) ===")
            for i, item in enumerate(result.ineligible_benefits, 1):
                benefit = item['benefit']
                reasons = item['reasons']
                lines.append(f"{i}. {benefit.procedure_name}")
                lines.append(f"   Status: ✗ INELIGIBLE")
                lines.append(f"   Reasons:")
                for reason in reasons:
                    lines.append(f"     - {reason}")
                lines.append("")
        
        # Summary
        lines.append(f"Total Eligible Coverage: ₹{result.total_eligible_coverage:,.0f}")
        
        # Validation notes
        if result.validation_notes:
            lines.append("")
            lines.append("Notes:")
            for note in result.validation_notes:
                lines.append(f"  - {note}")
        
        return "\n".join(lines)
    
    def _format_alternative_procedures(self, alternatives) -> str:
        """Format alternative procedures for display."""
        lines = ["Similar Procedures:"]
        lines.append(f'Query: "{alternatives.query}"')
        lines.append("")
        
        if alternatives.alternatives:
            lines.append(f"=== ALTERNATIVE PROCEDURES ({len(alternatives.alternatives)}) ===")
            for i, alt in enumerate(alternatives.alternatives, 1):
                similarity_pct = int(alt.similarity_score * 100)
                lines.append(f"{i}. {alt.procedure_name} (Similarity: {similarity_pct}%)")
                lines.append(f"   Package Code: {alt.package_code}")
                lines.append(f"   Package Rate: ₹{alt.package_rate:,.0f}")
                lines.append(f"   Pre-auth Required: {'Yes' if alt.pre_auth_required else 'No'}")
                lines.append(f"   Hospital Tier: {alt.hospital_tier.title()}")
                lines.append(f"   Specialty: {alt.specialty}")
                lines.append("")
        else:
            lines.append("No similar procedures found.")
        
        return "\n".join(lines)
    
    async def run(self):
        """Run the MCP server."""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )


def main():
    """Main entry point for the server."""
    server = SarthiRegistryServer()
    asyncio.run(server.run())


if __name__ == "__main__":
    main()
