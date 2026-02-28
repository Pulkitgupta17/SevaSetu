"""Unit tests for benefit matching and eligibility validation."""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from src.models import (
    MedicalCodes, Benefit, BenefitMatches, 
    EligibilityResult, AlternativeProcedure, AlternativeProcedures
)
from src.benefit_matcher import BenefitMatcher
from src.eligibility_validator import EligibilityValidator


class TestBenefitMatcher:
    """Test cases for BenefitMatcher."""
    
    @pytest.fixture
    def mock_opensearch(self):
        """Create mock OpenSearch service."""
        mock = Mock()
        mock.search_benefits_by_codes = AsyncMock()
        mock.search_similar_procedures = AsyncMock()
        return mock
    
    @pytest.fixture
    def benefit_matcher(self, mock_opensearch):
        """Create BenefitMatcher instance with mock OpenSearch."""
        return BenefitMatcher(mock_opensearch)
    
    @pytest.fixture
    def sample_benefits(self):
        """Create sample benefits for testing."""
        return [
            Benefit(
                package_code="PKG001",
                package_name="Diabetes Management",
                procedure_code="PROC001",
                procedure_name="Diabetes Consultation",
                package_rate=5000.0,
                pre_auth_required=False,
                hospital_tier="secondary",
                specialty="Endocrinology",
                eligibility_criteria=["PM-JAY enrolled", "Age 18+"],
                icd10_mapping=["E11.9"],
                snomed_mapping=["44054006"]
            ),
            Benefit(
                package_code="PKG002",
                package_name="Hypertension Management",
                procedure_code="PROC002",
                procedure_name="Hypertension Treatment",
                package_rate=3000.0,
                pre_auth_required=False,
                hospital_tier="primary",
                specialty="Cardiology",
                eligibility_criteria=["PM-JAY enrolled"],
                icd10_mapping=["I10"],
                snomed_mapping=[]
            )
        ]
    
    @pytest.mark.asyncio
    async def test_search_benefits_with_direct_matches(
        self, benefit_matcher, mock_opensearch, sample_benefits
    ):
        """Test searching benefits with direct matches."""
        # Arrange
        mock_opensearch.search_benefits_by_codes.return_value = {
            "direct_matches": sample_benefits,
            "related_benefits": []
        }
        
        codes = MedicalCodes(
            icd10_codes=["E11.9", "I10"],
            snomed_codes=["44054006"]
        )
        
        # Act
        result = await benefit_matcher.search_benefits(codes)
        
        # Assert
        assert isinstance(result, BenefitMatches)
        assert len(result.direct_matches) == 2
        assert result.total_coverage == 8000.0
        assert "PM-JAY enrolled" in result.eligibility_requirements
        mock_opensearch.search_benefits_by_codes.assert_called_once_with(codes)
    
    @pytest.mark.asyncio
    async def test_search_benefits_with_related_benefits(
        self, benefit_matcher, mock_opensearch, sample_benefits
    ):
        """Test searching benefits with related benefits."""
        # Arrange
        mock_opensearch.search_benefits_by_codes.return_value = {
            "direct_matches": [sample_benefits[0]],
            "related_benefits": [sample_benefits[1]]
        }
        
        codes = MedicalCodes(icd10_codes=["E11.9"])
        
        # Act
        result = await benefit_matcher.search_benefits(codes)
        
        # Assert
        assert len(result.direct_matches) == 1
        assert len(result.related_benefits) == 1
        assert result.total_coverage == 5000.0
    
    @pytest.mark.asyncio
    async def test_search_benefits_no_matches(
        self, benefit_matcher, mock_opensearch
    ):
        """Test searching benefits with no matches."""
        # Arrange
        mock_opensearch.search_benefits_by_codes.return_value = {
            "direct_matches": [],
            "related_benefits": []
        }
        
        codes = MedicalCodes(icd10_codes=["Z99.9"])
        
        # Act
        result = await benefit_matcher.search_benefits(codes)
        
        # Assert
        assert len(result.direct_matches) == 0
        assert len(result.related_benefits) == 0
        assert result.total_coverage == 0.0
        assert len(result.eligibility_requirements) == 0
    
    @pytest.mark.asyncio
    async def test_get_similar_procedures(
        self, benefit_matcher, mock_opensearch, sample_benefits
    ):
        """Test getting similar procedures."""
        # Arrange
        mock_opensearch.search_similar_procedures.return_value = [
            {
                "benefit": sample_benefits[0],
                "similarity_score": 0.85
            },
            {
                "benefit": sample_benefits[1],
                "similarity_score": 0.72
            }
        ]
        
        procedure_name = "Diabetes Treatment"
        
        # Act
        result = await benefit_matcher.get_similar_procedures(procedure_name)
        
        # Assert
        assert isinstance(result, AlternativeProcedures)
        assert result.query == procedure_name
        assert len(result.alternatives) == 2
        assert result.alternatives[0].similarity_score == 0.85
        assert result.alternatives[0].procedure_name == "Diabetes Consultation"
        mock_opensearch.search_similar_procedures.assert_called_once_with(
            procedure_name, max_results=10
        )
    
    def test_extract_common_eligibility_single_benefit(
        self, benefit_matcher, sample_benefits
    ):
        """Test extracting common eligibility from single benefit."""
        # Act
        result = benefit_matcher._extract_common_eligibility([sample_benefits[0]])
        
        # Assert
        assert "PM-JAY enrolled" in result
        assert "Age 18+" in result
    
    def test_extract_common_eligibility_multiple_benefits(
        self, benefit_matcher, sample_benefits
    ):
        """Test extracting common eligibility from multiple benefits."""
        # Act
        result = benefit_matcher._extract_common_eligibility(sample_benefits)
        
        # Assert
        # Only "PM-JAY enrolled" appears in both benefits (100%)
        assert "PM-JAY enrolled" in result
        # "Age 18+" only appears in one benefit (50%), should still be included
        assert "Age 18+" in result
    
    def test_extract_common_eligibility_empty_list(self, benefit_matcher):
        """Test extracting common eligibility from empty list."""
        # Act
        result = benefit_matcher._extract_common_eligibility([])
        
        # Assert
        assert result == []


class TestEligibilityValidator:
    """Test cases for EligibilityValidator."""
    
    @pytest.fixture
    def validator(self):
        """Create EligibilityValidator instance."""
        return EligibilityValidator()
    
    @pytest.fixture
    def sample_benefits(self):
        """Create sample benefits for testing."""
        return BenefitMatches(
            direct_matches=[
                Benefit(
                    package_code="PKG001",
                    package_name="Diabetes Management",
                    procedure_code="PROC001",
                    procedure_name="Diabetes Consultation",
                    package_rate=5000.0,
                    pre_auth_required=False,
                    hospital_tier="secondary",
                    specialty="Endocrinology",
                    eligibility_criteria=["PM-JAY enrolled", "Age 18+"],
                    restrictions={
                        "age_limit": {"min": 18, "max": 80}
                    }
                ),
                Benefit(
                    package_code="PKG002",
                    package_name="Pediatric Care",
                    procedure_code="PROC002",
                    procedure_name="Child Health Checkup",
                    package_rate=2000.0,
                    pre_auth_required=False,
                    hospital_tier="primary",
                    specialty="Pediatrics",
                    eligibility_criteria=["PM-JAY enrolled"],
                    restrictions={
                        "age_limit": {"min": 0, "max": 18}
                    }
                )
            ],
            related_benefits=[],
            total_coverage=7000.0,
            eligibility_requirements=["PM-JAY enrolled"]
        )
    
    @pytest.mark.asyncio
    async def test_validate_eligibility_all_eligible(
        self, validator, sample_benefits
    ):
        """Test validation when patient is eligible for all benefits."""
        # Arrange
        patient_data = {
            "age": 45,
            "gender": "male",
            "pmjay_enrolled": True,
            "coverage_status": "active"
        }
        
        # Act
        result = await validator.validate_eligibility(
            patient_id="ABHA123456789",
            benefits=sample_benefits,
            patient_data=patient_data
        )
        
        # Assert
        assert isinstance(result, EligibilityResult)
        assert result.patient_id == "ABHA123456789"
        assert len(result.eligible_benefits) == 1  # Only diabetes (age 45)
        assert len(result.ineligible_benefits) == 1  # Pediatric (age > 18)
        assert result.total_eligible_coverage == 5000.0
    
    @pytest.mark.asyncio
    async def test_validate_eligibility_age_restriction(
        self, validator, sample_benefits
    ):
        """Test validation with age restrictions."""
        # Arrange - patient too young for diabetes package
        patient_data = {
            "age": 15,
            "gender": "male",
            "pmjay_enrolled": True,
            "coverage_status": "active"
        }
        
        # Act
        result = await validator.validate_eligibility(
            patient_id="ABHA123456789",
            benefits=sample_benefits,
            patient_data=patient_data
        )
        
        # Assert
        assert len(result.eligible_benefits) == 1  # Only pediatric
        assert len(result.ineligible_benefits) == 1  # Diabetes
        assert result.eligible_benefits[0].procedure_name == "Child Health Checkup"
        assert result.total_eligible_coverage == 2000.0
    
    @pytest.mark.asyncio
    async def test_validate_eligibility_not_enrolled(
        self, validator, sample_benefits
    ):
        """Test validation when patient not enrolled in PM-JAY."""
        # Arrange
        patient_data = {
            "age": 45,
            "gender": "male",
            "pmjay_enrolled": False,
            "coverage_status": "active"
        }
        
        # Act
        result = await validator.validate_eligibility(
            patient_id="ABHA123456789",
            benefits=sample_benefits,
            patient_data=patient_data
        )
        
        # Assert
        assert len(result.eligible_benefits) == 0
        assert len(result.ineligible_benefits) == 2
        # Check that enrollment reason is in ineligible reasons
        for item in result.ineligible_benefits:
            assert any("not enrolled" in reason.lower() for reason in item['reasons'])
    
    @pytest.mark.asyncio
    async def test_validate_eligibility_inactive_coverage(
        self, validator, sample_benefits
    ):
        """Test validation when coverage is inactive."""
        # Arrange
        patient_data = {
            "age": 45,
            "gender": "male",
            "pmjay_enrolled": True,
            "coverage_status": "expired"
        }
        
        # Act
        result = await validator.validate_eligibility(
            patient_id="ABHA123456789",
            benefits=sample_benefits,
            patient_data=patient_data
        )
        
        # Assert
        assert len(result.eligible_benefits) == 0
        assert len(result.ineligible_benefits) == 2
    
    @pytest.mark.asyncio
    async def test_validate_eligibility_no_patient_data(
        self, validator, sample_benefits
    ):
        """Test validation without patient data."""
        # Act
        result = await validator.validate_eligibility(
            patient_id="ABHA123456789",
            benefits=sample_benefits,
            patient_data=None
        )
        
        # Assert
        # Without patient data, all benefits are assumed eligible
        assert len(result.eligible_benefits) == 2
        assert len(result.ineligible_benefits) == 0
        assert "Patient data not provided" in result.validation_notes[0]
    
    @pytest.mark.asyncio
    async def test_validate_eligibility_gender_restriction(self, validator):
        """Test validation with gender restrictions."""
        # Arrange
        benefits = BenefitMatches(
            direct_matches=[
                Benefit(
                    package_code="PKG003",
                    package_name="Maternity Care",
                    procedure_code="PROC003",
                    procedure_name="Prenatal Care",
                    package_rate=10000.0,
                    pre_auth_required=False,
                    hospital_tier="secondary",
                    specialty="Obstetrics",
                    eligibility_criteria=["PM-JAY enrolled", "Female only"],
                    restrictions={
                        "gender_specific": "female"
                    }
                )
            ],
            related_benefits=[],
            total_coverage=10000.0,
            eligibility_requirements=["PM-JAY enrolled"]
        )
        
        patient_data = {
            "age": 28,
            "gender": "male",
            "pmjay_enrolled": True,
            "coverage_status": "active"
        }
        
        # Act
        result = await validator.validate_eligibility(
            patient_id="ABHA123456789",
            benefits=benefits,
            patient_data=patient_data
        )
        
        # Assert
        assert len(result.eligible_benefits) == 0
        assert len(result.ineligible_benefits) == 1
        assert any("gender" in reason.lower() 
                  for reason in result.ineligible_benefits[0]['reasons'])
    
    def test_check_benefit_eligibility_eligible(self, validator):
        """Test checking eligibility for eligible patient."""
        # Arrange
        benefit = Benefit(
            package_code="PKG001",
            package_name="Test Package",
            procedure_code="PROC001",
            procedure_name="Test Procedure",
            package_rate=5000.0,
            pre_auth_required=False,
            hospital_tier="secondary",
            specialty="General",
            eligibility_criteria=["PM-JAY enrolled"],
            restrictions={
                "age_limit": {"min": 18, "max": 80}
            }
        )
        
        patient_data = {
            "age": 45,
            "gender": "male",
            "pmjay_enrolled": True,
            "coverage_status": "active"
        }
        
        # Act
        is_eligible, reasons = validator._check_benefit_eligibility(
            benefit, patient_data
        )
        
        # Assert
        assert is_eligible is True
        assert len(reasons) == 0
    
    def test_check_benefit_eligibility_age_too_young(self, validator):
        """Test checking eligibility when patient is too young."""
        # Arrange
        benefit = Benefit(
            package_code="PKG001",
            package_name="Test Package",
            procedure_code="PROC001",
            procedure_name="Test Procedure",
            package_rate=5000.0,
            pre_auth_required=False,
            hospital_tier="secondary",
            specialty="General",
            eligibility_criteria=["PM-JAY enrolled"],
            restrictions={
                "age_limit": {"min": 18, "max": 80}
            }
        )
        
        patient_data = {
            "age": 15,
            "pmjay_enrolled": True,
            "coverage_status": "active"
        }
        
        # Act
        is_eligible, reasons = validator._check_benefit_eligibility(
            benefit, patient_data
        )
        
        # Assert
        assert is_eligible is False
        assert len(reasons) == 1
        assert "below minimum" in reasons[0]
    
    def test_check_benefit_eligibility_age_too_old(self, validator):
        """Test checking eligibility when patient is too old."""
        # Arrange
        benefit = Benefit(
            package_code="PKG001",
            package_name="Test Package",
            procedure_code="PROC001",
            procedure_name="Test Procedure",
            package_rate=5000.0,
            pre_auth_required=False,
            hospital_tier="secondary",
            specialty="General",
            eligibility_criteria=["PM-JAY enrolled"],
            restrictions={
                "age_limit": {"min": 18, "max": 80}
            }
        )
        
        patient_data = {
            "age": 85,
            "pmjay_enrolled": True,
            "coverage_status": "active"
        }
        
        # Act
        is_eligible, reasons = validator._check_benefit_eligibility(
            benefit, patient_data
        )
        
        # Assert
        assert is_eligible is False
        assert len(reasons) == 1
        assert "above maximum" in reasons[0]
