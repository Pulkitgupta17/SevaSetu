"""Unit tests for data source verification."""

import pytest
from datetime import datetime

from src.data_source_verifier import (
    DataSourceVerifier,
    DataSource,
    VerificationStatus,
    DataProvenance
)
from src.models import Benefit, BenefitMatches, AlternativeProcedures, AlternativeProcedure


class TestDataProvenance:
    """Tests for DataProvenance class."""
    
    def test_data_provenance_creation(self):
        """Test creating a DataProvenance instance."""
        provenance = DataProvenance(
            source=DataSource.NHA_REGISTRY,
            source_id="PKG001",
            retrieved_at=datetime.utcnow(),
            verification_status=VerificationStatus.VERIFIED,
            metadata={"test": "value"}
        )
        
        assert provenance.source == DataSource.NHA_REGISTRY
        assert provenance.source_id == "PKG001"
        assert provenance.verification_status == VerificationStatus.VERIFIED
        assert provenance.metadata["test"] == "value"
    
    def test_data_provenance_to_dict(self):
        """Test converting DataProvenance to dictionary."""
        now = datetime.utcnow()
        provenance = DataProvenance(
            source=DataSource.OPENSEARCH_INDEX,
            source_id="PKG002",
            retrieved_at=now,
            verification_status=VerificationStatus.VERIFIED
        )
        
        result = provenance.to_dict()
        
        assert result["source"] == "opensearch_index"
        assert result["source_id"] == "PKG002"
        assert result["verification_status"] == "verified"
        assert result["retrieved_at"] == now.isoformat()


class TestDataSourceVerifier:
    """Tests for DataSourceVerifier class."""
    
    @pytest.fixture
    def verifier(self):
        """Create a DataSourceVerifier instance."""
        return DataSourceVerifier()
    
    @pytest.fixture
    def valid_benefit(self):
        """Create a valid benefit for testing."""
        return Benefit(
            package_code="PKG001",
            package_name="Test Package",
            procedure_code="PROC001",
            procedure_name="Test Procedure",
            package_rate=10000.0,
            pre_auth_required=True,
            hospital_tier="secondary",
            specialty="Cardiology"
        )
    
    def test_verify_benefit_from_verified_source(self, verifier, valid_benefit):
        """Test verifying a benefit from a verified source."""
        provenance = verifier.verify_benefit(
            valid_benefit,
            DataSource.OPENSEARCH_INDEX
        )
        
        assert provenance.verification_status == VerificationStatus.VERIFIED
        assert provenance.source == DataSource.OPENSEARCH_INDEX
        assert provenance.source_id == "PKG001"
    
    def test_verify_benefit_from_unverified_source(self, verifier, valid_benefit):
        """Test verifying a benefit from an unverified source."""
        provenance = verifier.verify_benefit(
            valid_benefit,
            DataSource.UNKNOWN
        )
        
        assert provenance.verification_status == VerificationStatus.UNVERIFIED
        assert provenance.source == DataSource.UNKNOWN
    
    def test_verify_benefit_with_invalid_structure(self, verifier):
        """Test verifying a benefit with invalid structure."""
        invalid_benefit = Benefit(
            package_code="",  # Empty package code
            package_name="Test",
            procedure_code="PROC001",
            procedure_name="Test Procedure",
            package_rate=10000.0,
            pre_auth_required=False,
            hospital_tier="secondary",
            specialty="Cardiology"
        )
        
        provenance = verifier.verify_benefit(
            invalid_benefit,
            DataSource.OPENSEARCH_INDEX
        )
        
        assert provenance.verification_status == VerificationStatus.FAILED
    
    def test_verify_benefit_with_negative_rate(self, verifier):
        """Test verifying a benefit with negative package rate."""
        invalid_benefit = Benefit(
            package_code="PKG001",
            package_name="Test",
            procedure_code="PROC001",
            procedure_name="Test Procedure",
            package_rate=-1000.0,  # Negative rate
            pre_auth_required=False,
            hospital_tier="secondary",
            specialty="Cardiology"
        )
        
        provenance = verifier.verify_benefit(
            invalid_benefit,
            DataSource.OPENSEARCH_INDEX
        )
        
        assert provenance.verification_status == VerificationStatus.FAILED
    
    def test_verify_benefit_with_invalid_tier(self, verifier):
        """Test verifying a benefit with invalid hospital tier."""
        invalid_benefit = Benefit(
            package_code="PKG001",
            package_name="Test",
            procedure_code="PROC001",
            procedure_name="Test Procedure",
            package_rate=10000.0,
            pre_auth_required=False,
            hospital_tier="invalid_tier",  # Invalid tier
            specialty="Cardiology"
        )
        
        provenance = verifier.verify_benefit(
            invalid_benefit,
            DataSource.OPENSEARCH_INDEX
        )
        
        assert provenance.verification_status == VerificationStatus.FAILED
    
    def test_verify_benefit_matches(self, verifier, valid_benefit):
        """Test verifying benefit matches."""
        matches = BenefitMatches(
            direct_matches=[valid_benefit],
            related_benefits=[],
            total_coverage=10000.0,
            eligibility_requirements=[]
        )
        
        report = verifier.verify_benefit_matches(matches)
        
        assert report["verified_count"] == 1
        assert report["unverified_count"] == 0
        assert report["failed_count"] == 0
        assert report["overall_status"] == "verified"
        assert len(report["direct_matches_provenance"]) == 1
    
    def test_verify_benefit_matches_with_mixed_status(self, verifier, valid_benefit):
        """Test verifying benefit matches with mixed verification status."""
        invalid_benefit = Benefit(
            package_code="",
            package_name="Invalid",
            procedure_code="PROC002",
            procedure_name="Invalid Procedure",
            package_rate=5000.0,
            pre_auth_required=False,
            hospital_tier="primary",
            specialty="General"
        )
        
        matches = BenefitMatches(
            direct_matches=[valid_benefit, invalid_benefit],
            related_benefits=[],
            total_coverage=15000.0,
            eligibility_requirements=[]
        )
        
        report = verifier.verify_benefit_matches(matches)
        
        assert report["verified_count"] == 1
        assert report["failed_count"] == 1
        assert report["overall_status"] == "failed"
    
    def test_verify_alternative_procedures(self, verifier):
        """Test verifying alternative procedures."""
        alt = AlternativeProcedure(
            procedure_name="Alternative Procedure",
            package_code="PKG002",
            package_rate=8000.0,
            similarity_score=0.85,
            pre_auth_required=False,
            hospital_tier="secondary",
            specialty="Orthopedics"
        )
        
        alternatives = AlternativeProcedures(
            query="test procedure",
            alternatives=[alt],
            search_method="semantic"
        )
        
        report = verifier.verify_alternative_procedures(alternatives)
        
        assert report["verified_count"] == 1
        assert report["overall_status"] == "verified"
    
    def test_filter_unverified_benefits(self, verifier, valid_benefit):
        """Test filtering unverified benefits."""
        invalid_benefit = Benefit(
            package_code="",
            package_name="Invalid",
            procedure_code="PROC002",
            procedure_name="Invalid Procedure",
            package_rate=5000.0,
            pre_auth_required=False,
            hospital_tier="primary",
            specialty="General"
        )
        
        matches = BenefitMatches(
            direct_matches=[valid_benefit, invalid_benefit],
            related_benefits=[],
            total_coverage=15000.0,
            eligibility_requirements=[]
        )
        
        filtered = verifier.filter_unverified_benefits(matches)
        
        assert len(filtered.direct_matches) == 1
        assert filtered.direct_matches[0].package_code == "PKG001"
        assert filtered.total_coverage == 10000.0
    
    def test_get_provenance_from_cache(self, verifier, valid_benefit):
        """Test retrieving provenance from cache."""
        # Verify benefit to cache it
        verifier.verify_benefit(valid_benefit)
        
        # Retrieve from cache
        cached = verifier.get_provenance("PKG001")
        
        assert cached is not None
        assert cached.source_id == "PKG001"
        assert cached.verification_status == VerificationStatus.VERIFIED
    
    def test_get_provenance_not_in_cache(self, verifier):
        """Test retrieving provenance that's not in cache."""
        cached = verifier.get_provenance("NONEXISTENT")
        
        assert cached is None
    
    def test_add_verification_metadata(self, verifier):
        """Test adding verification metadata to response."""
        report = {
            "overall_status": "verified",
            "verified_count": 5,
            "unverified_count": 0,
            "failed_count": 0
        }
        
        original_response = "Test response"
        enhanced = verifier.add_verification_metadata(original_response, report)
        
        assert "Test response" in enhanced
        assert "DATA SOURCE VERIFICATION" in enhanced
        assert "Overall Status: VERIFIED" in enhanced
        assert "Verified Benefits: 5" in enhanced
        assert "NHA registry" in enhanced
    
    def test_add_verification_metadata_with_failures(self, verifier):
        """Test adding verification metadata with failures."""
        report = {
            "overall_status": "failed",
            "verified_count": 3,
            "unverified_count": 1,
            "failed_count": 2
        }
        
        original_response = "Test response"
        enhanced = verifier.add_verification_metadata(original_response, report)
        
        assert "Overall Status: FAILED" in enhanced
        assert "Verified Benefits: 3" in enhanced
        assert "Unverified Benefits: 1" in enhanced
        assert "Failed Verification: 2" in enhanced
    
    def test_validate_benefit_structure_all_valid(self, verifier, valid_benefit):
        """Test validating a fully valid benefit structure."""
        is_valid = verifier._validate_benefit_structure(valid_benefit)
        
        assert is_valid is True
    
    def test_validate_benefit_structure_missing_fields(self, verifier):
        """Test validating benefit with missing required fields."""
        benefit = Benefit(
            package_code="PKG001",
            package_name="",  # Empty name
            procedure_code="PROC001",
            procedure_name="",  # Empty procedure name
            package_rate=10000.0,
            pre_auth_required=False,
            hospital_tier="secondary",
            specialty="Cardiology"
        )
        
        is_valid = verifier._validate_benefit_structure(benefit)
        
        assert is_valid is False
    
    def test_validate_benefit_structure_short_package_code(self, verifier):
        """Test validating benefit with too short package code."""
        benefit = Benefit(
            package_code="AB",  # Too short
            package_name="Test",
            procedure_code="PROC001",
            procedure_name="Test Procedure",
            package_rate=10000.0,
            pre_auth_required=False,
            hospital_tier="secondary",
            specialty="Cardiology"
        )
        
        is_valid = verifier._validate_benefit_structure(benefit)
        
        assert is_valid is False
