"""Benefit matching service for PM-JAY registry."""

from typing import List, Dict, Any, Optional
from .models import MedicalCodes, Benefit, BenefitMatches, AlternativeProcedures, AlternativeProcedure
from .opensearch_service import OpenSearchService
from .data_source_verifier import DataSourceVerifier, DataSource


class BenefitMatcher:
    """Service for matching medical codes to PM-JAY benefits."""
    
    def __init__(
        self,
        opensearch_service: OpenSearchService,
        data_verifier: Optional[DataSourceVerifier] = None
    ):
        """Initialize benefit matcher.
        
        Args:
            opensearch_service: OpenSearch service instance
            data_verifier: Data source verifier (optional, creates new if not provided)
        """
        self.opensearch = opensearch_service
        self.data_verifier = data_verifier or DataSourceVerifier()
    
    async def search_benefits(self, codes: MedicalCodes) -> BenefitMatches:
        """Search for benefits matching medical codes.
        
        Args:
            codes: Medical codes to search for
            
        Returns:
            BenefitMatches with direct and related benefits (verified only)
        """
        # Search OpenSearch for matches
        results = await self.opensearch.search_benefits_by_codes(codes)
        
        direct_matches = results['direct_matches']
        related_benefits = results['related_benefits']
        
        # Verify all benefits
        for benefit in direct_matches:
            self.data_verifier.verify_benefit(benefit, DataSource.OPENSEARCH_INDEX)
        
        for benefit in related_benefits:
            self.data_verifier.verify_benefit(benefit, DataSource.OPENSEARCH_INDEX)
        
        # Calculate total coverage
        total_coverage = sum(b.package_rate for b in direct_matches)
        
        # Extract common eligibility requirements
        eligibility_requirements = self._extract_common_eligibility(direct_matches)
        
        matches = BenefitMatches(
            direct_matches=direct_matches,
            related_benefits=related_benefits,
            total_coverage=total_coverage,
            eligibility_requirements=eligibility_requirements
        )
        
        # Filter to only verified benefits
        verified_matches = self.data_verifier.filter_unverified_benefits(matches)
        
        return verified_matches
    
    async def get_similar_procedures(self, procedure_name: str) -> AlternativeProcedures:
        """Find similar procedures for a given procedure name.
        
        Args:
            procedure_name: Procedure name to find alternatives for
            
        Returns:
            AlternativeProcedures with similar covered procedures (verified only)
        """
        # Search for similar procedures using semantic search
        results = await self.opensearch.search_similar_procedures(
            procedure_name,
            max_results=10
        )
        
        # Convert to AlternativeProcedure models
        alternatives = []
        for result in results:
            benefit = result['benefit']
            similarity_score = result['similarity_score']
            
            # Verify benefit
            provenance = self.data_verifier.verify_benefit(
                benefit,
                DataSource.OPENSEARCH_INDEX
            )
            
            # Only include verified benefits
            if provenance.verification_status.value == "verified":
                alternative = AlternativeProcedure(
                    procedure_name=benefit.procedure_name,
                    package_code=benefit.package_code,
                    package_rate=benefit.package_rate,
                    similarity_score=similarity_score,
                    pre_auth_required=benefit.pre_auth_required,
                    hospital_tier=benefit.hospital_tier,
                    specialty=benefit.specialty
                )
                alternatives.append(alternative)
        
        return AlternativeProcedures(
            query=procedure_name,
            alternatives=alternatives,
            search_method="semantic"
        )
    
    def _extract_common_eligibility(self, benefits: List[Benefit]) -> List[str]:
        """Extract common eligibility requirements from benefits.
        
        Args:
            benefits: List of benefits
            
        Returns:
            List of common eligibility requirements
        """
        if not benefits:
            return []
        
        # Count requirement occurrences
        requirement_counts: Dict[str, int] = {}
        for benefit in benefits:
            for req in benefit.eligibility_criteria:
                requirement_counts[req] = requirement_counts.get(req, 0) + 1
        
        # Return requirements that appear in at least 50% of benefits
        threshold = len(benefits) * 0.5
        common_requirements = [
            req for req, count in requirement_counts.items()
            if count >= threshold
        ]
        
        return common_requirements
    
    def get_verification_report(self, matches: BenefitMatches) -> Dict[str, Any]:
        """Get verification report for benefit matches.
        
        Args:
            matches: Benefit matches to get report for
            
        Returns:
            Verification report dictionary
        """
        return self.data_verifier.verify_benefit_matches(matches, DataSource.OPENSEARCH_INDEX)
    
    def get_alternatives_verification_report(
        self,
        alternatives: AlternativeProcedures
    ) -> Dict[str, Any]:
        """Get verification report for alternative procedures.
        
        Args:
            alternatives: Alternative procedures to get report for
            
        Returns:
            Verification report dictionary
        """
        return self.data_verifier.verify_alternative_procedures(
            alternatives,
            DataSource.OPENSEARCH_INDEX
        )
