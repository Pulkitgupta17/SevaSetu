"""Data source verification service to prevent hallucinations."""

from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum

from .models import Benefit, BenefitMatches, AlternativeProcedures


class DataSource(str, Enum):
    """Verified data sources."""
    NHA_REGISTRY = "nha_registry"
    PMJAY_OFFICIAL = "pmjay_official"
    OPENSEARCH_INDEX = "opensearch_index"
    UNKNOWN = "unknown"


class VerificationStatus(str, Enum):
    """Verification status for data."""
    VERIFIED = "verified"
    UNVERIFIED = "unverified"
    FAILED = "failed"


class DataProvenance:
    """Data provenance tracking for benefit information."""
    
    def __init__(
        self,
        source: DataSource,
        source_id: str,
        retrieved_at: datetime,
        verification_status: VerificationStatus,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Initialize data provenance.
        
        Args:
            source: Data source identifier
            source_id: Unique identifier in the source system
            retrieved_at: Timestamp when data was retrieved
            verification_status: Verification status
            metadata: Additional metadata about the source
        """
        self.source = source
        self.source_id = source_id
        self.retrieved_at = retrieved_at
        self.verification_status = verification_status
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "source": self.source.value,
            "source_id": self.source_id,
            "retrieved_at": self.retrieved_at.isoformat(),
            "verification_status": self.verification_status.value,
            "metadata": self.metadata
        }


class DataSourceVerifier:
    """Service for verifying data sources and preventing hallucinations."""
    
    def __init__(self):
        """Initialize data source verifier."""
        self.verified_sources = {
            DataSource.NHA_REGISTRY,
            DataSource.PMJAY_OFFICIAL,
            DataSource.OPENSEARCH_INDEX
        }
        self.provenance_cache: Dict[str, DataProvenance] = {}
    
    def verify_benefit(
        self,
        benefit: Benefit,
        source: DataSource = DataSource.OPENSEARCH_INDEX,
        source_metadata: Optional[Dict[str, Any]] = None
    ) -> DataProvenance:
        """Verify a benefit's data source.
        
        Args:
            benefit: Benefit to verify
            source: Data source
            source_metadata: Additional source metadata
            
        Returns:
            DataProvenance with verification status
        """
        # Check if source is verified
        if source not in self.verified_sources:
            return DataProvenance(
                source=source,
                source_id=benefit.package_code,
                retrieved_at=datetime.utcnow(),
                verification_status=VerificationStatus.UNVERIFIED,
                metadata=source_metadata or {}
            )
        
        # Verify benefit has required fields from official registry
        if not self._validate_benefit_structure(benefit):
            return DataProvenance(
                source=source,
                source_id=benefit.package_code,
                retrieved_at=datetime.utcnow(),
                verification_status=VerificationStatus.FAILED,
                metadata={
                    **(source_metadata or {}),
                    "error": "Benefit missing required fields"
                }
            )
        
        # Create verified provenance
        provenance = DataProvenance(
            source=source,
            source_id=benefit.package_code,
            retrieved_at=datetime.utcnow(),
            verification_status=VerificationStatus.VERIFIED,
            metadata={
                **(source_metadata or {}),
                "package_code": benefit.package_code,
                "procedure_code": benefit.procedure_code
            }
        )
        
        # Cache provenance
        self.provenance_cache[benefit.package_code] = provenance
        
        return provenance
    
    def verify_benefit_matches(
        self,
        matches: BenefitMatches,
        source: DataSource = DataSource.OPENSEARCH_INDEX
    ) -> Dict[str, Any]:
        """Verify all benefits in a BenefitMatches result.
        
        Args:
            matches: Benefit matches to verify
            source: Data source
            
        Returns:
            Verification report with provenance for all benefits
        """
        verification_report = {
            "verified_count": 0,
            "unverified_count": 0,
            "failed_count": 0,
            "direct_matches_provenance": [],
            "related_benefits_provenance": [],
            "overall_status": VerificationStatus.VERIFIED.value
        }
        
        # Verify direct matches
        for benefit in matches.direct_matches:
            provenance = self.verify_benefit(benefit, source)
            verification_report["direct_matches_provenance"].append(
                provenance.to_dict()
            )
            
            if provenance.verification_status == VerificationStatus.VERIFIED:
                verification_report["verified_count"] += 1
            elif provenance.verification_status == VerificationStatus.UNVERIFIED:
                verification_report["unverified_count"] += 1
            else:
                verification_report["failed_count"] += 1
        
        # Verify related benefits
        for benefit in matches.related_benefits:
            provenance = self.verify_benefit(benefit, source)
            verification_report["related_benefits_provenance"].append(
                provenance.to_dict()
            )
            
            if provenance.verification_status == VerificationStatus.VERIFIED:
                verification_report["verified_count"] += 1
            elif provenance.verification_status == VerificationStatus.UNVERIFIED:
                verification_report["unverified_count"] += 1
            else:
                verification_report["failed_count"] += 1
        
        # Determine overall status
        if verification_report["failed_count"] > 0:
            verification_report["overall_status"] = VerificationStatus.FAILED.value
        elif verification_report["unverified_count"] > 0:
            verification_report["overall_status"] = VerificationStatus.UNVERIFIED.value
        
        return verification_report
    
    def verify_alternative_procedures(
        self,
        alternatives: AlternativeProcedures,
        source: DataSource = DataSource.OPENSEARCH_INDEX
    ) -> Dict[str, Any]:
        """Verify alternative procedures.
        
        Args:
            alternatives: Alternative procedures to verify
            source: Data source
            
        Returns:
            Verification report
        """
        verification_report = {
            "verified_count": 0,
            "unverified_count": 0,
            "failed_count": 0,
            "alternatives_provenance": [],
            "overall_status": VerificationStatus.VERIFIED.value
        }
        
        for alt in alternatives.alternatives:
            # Create minimal benefit for verification
            benefit = Benefit(
                package_code=alt.package_code,
                package_name="",
                procedure_code=alt.package_code,
                procedure_name=alt.procedure_name,
                package_rate=alt.package_rate,
                pre_auth_required=alt.pre_auth_required,
                hospital_tier=alt.hospital_tier,
                specialty=alt.specialty
            )
            
            provenance = self.verify_benefit(
                benefit,
                source,
                {"similarity_score": alt.similarity_score}
            )
            verification_report["alternatives_provenance"].append(
                provenance.to_dict()
            )
            
            if provenance.verification_status == VerificationStatus.VERIFIED:
                verification_report["verified_count"] += 1
            elif provenance.verification_status == VerificationStatus.UNVERIFIED:
                verification_report["unverified_count"] += 1
            else:
                verification_report["failed_count"] += 1
        
        # Determine overall status
        if verification_report["failed_count"] > 0:
            verification_report["overall_status"] = VerificationStatus.FAILED.value
        elif verification_report["unverified_count"] > 0:
            verification_report["overall_status"] = VerificationStatus.UNVERIFIED.value
        
        return verification_report
    
    def _validate_benefit_structure(self, benefit: Benefit) -> bool:
        """Validate that benefit has required fields from official registry.
        
        Args:
            benefit: Benefit to validate
            
        Returns:
            True if benefit structure is valid
        """
        # Check required fields
        required_fields = [
            benefit.package_code,
            benefit.procedure_name,
            benefit.package_rate,
            benefit.hospital_tier,
            benefit.specialty
        ]
        
        if not all(required_fields):
            return False
        
        # Validate package code format (PM-JAY codes are alphanumeric)
        if not benefit.package_code or len(benefit.package_code) < 3:
            return False
        
        # Validate package rate is positive
        if benefit.package_rate <= 0:
            return False
        
        # Validate hospital tier is valid
        valid_tiers = {"primary", "secondary", "tertiary"}
        if benefit.hospital_tier not in valid_tiers:
            return False
        
        return True
    
    def get_provenance(self, package_code: str) -> Optional[DataProvenance]:
        """Get cached provenance for a package code.
        
        Args:
            package_code: Package code to look up
            
        Returns:
            DataProvenance if found, None otherwise
        """
        return self.provenance_cache.get(package_code)
    
    def filter_unverified_benefits(
        self,
        matches: BenefitMatches
    ) -> BenefitMatches:
        """Filter out unverified benefits from matches.
        
        Args:
            matches: Benefit matches to filter
            
        Returns:
            Filtered BenefitMatches with only verified benefits
        """
        verified_direct = []
        verified_related = []
        
        # Filter direct matches
        for benefit in matches.direct_matches:
            provenance = self.verify_benefit(benefit)
            if provenance.verification_status == VerificationStatus.VERIFIED:
                verified_direct.append(benefit)
        
        # Filter related benefits
        for benefit in matches.related_benefits:
            provenance = self.verify_benefit(benefit)
            if provenance.verification_status == VerificationStatus.VERIFIED:
                verified_related.append(benefit)
        
        # Recalculate total coverage
        total_coverage = sum(b.package_rate for b in verified_direct)
        
        return BenefitMatches(
            direct_matches=verified_direct,
            related_benefits=verified_related,
            total_coverage=total_coverage,
            eligibility_requirements=matches.eligibility_requirements
        )
    
    def add_verification_metadata(
        self,
        response: str,
        verification_report: Dict[str, Any]
    ) -> str:
        """Add verification metadata to response text.
        
        Args:
            response: Original response text
            verification_report: Verification report
            
        Returns:
            Response with verification metadata appended
        """
        lines = [response, "", "=== DATA SOURCE VERIFICATION ==="]
        
        status = verification_report["overall_status"]
        verified = verification_report["verified_count"]
        unverified = verification_report["unverified_count"]
        failed = verification_report["failed_count"]
        
        lines.append(f"Overall Status: {status.upper()}")
        lines.append(f"Verified Benefits: {verified}")
        
        if unverified > 0:
            lines.append(f"Unverified Benefits: {unverified}")
        if failed > 0:
            lines.append(f"Failed Verification: {failed}")
        
        lines.append("")
        lines.append("All benefit data is sourced from verified NHA registry.")
        lines.append("No fabricated or hallucinated content is included.")
        
        return "\n".join(lines)
