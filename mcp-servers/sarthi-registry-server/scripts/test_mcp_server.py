"""Test script for Scheme Sarthi MCP Server."""

import asyncio
import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models import MedicalCodes, BenefitMatches, Benefit
from src.opensearch_service import OpenSearchService
from src.benefit_matcher import BenefitMatcher
from src.eligibility_validator import EligibilityValidator


async def test_benefit_search():
    """Test benefit search functionality."""
    print("="*60)
    print("Test 1: Benefit Search")
    print("="*60)
    
    try:
        # Initialize services
        opensearch = OpenSearchService()
        matcher = BenefitMatcher(opensearch)
        
        # Test with diabetes and hypertension codes
        codes = MedicalCodes(
            icd10_codes=["E11.9", "I10"],
            snomed_codes=["44054006"],
            procedure_codes=[]
        )
        
        print(f"\nSearching for benefits with:")
        print(f"  ICD-10: {codes.icd10_codes}")
        print(f"  SNOMED: {codes.snomed_codes}")

        
        # Search for benefits
        matches = await matcher.search_benefits(codes)
        
        print(f"\nResults:")
        print(f"  Direct matches: {len(matches.direct_matches)}")
        print(f"  Related benefits: {len(matches.related_benefits)}")
        print(f"  Total coverage: ₹{matches.total_coverage:,.0f}")
        
        if matches.direct_matches:
            print(f"\nDirect Matches:")
            for benefit in matches.direct_matches[:3]:
                print(f"  - {benefit.procedure_name} (₹{benefit.package_rate:,.0f})")
        
        if matches.related_benefits:
            print(f"\nRelated Benefits:")
            for benefit in matches.related_benefits[:3]:
                print(f"  - {benefit.procedure_name} (₹{benefit.package_rate:,.0f})")
        
        print("\n✓ Test passed!")
        return True
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_eligibility_validation():
    """Test eligibility validation functionality."""
    print("\n" + "="*60)
    print("Test 2: Eligibility Validation")
    print("="*60)
    
    try:
        # Initialize validator
        validator = EligibilityValidator()
        
        # Create sample benefits
        sample_benefits = BenefitMatches(
            direct_matches=[
                Benefit(
                    package_code="PKG001",
                    package_name="Diabetes Management Package",
                    procedure_code="PROC001",
                    procedure_name="Diabetes Consultation and Treatment",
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
                    package_name="Cardiac Surgery Package",
                    procedure_code="PROC002",
                    procedure_name="Coronary Artery Bypass Graft",
                    package_rate=150000.0,
                    pre_auth_required=True,
                    hospital_tier="tertiary",
                    specialty="Cardiology",
                    eligibility_criteria=["PM-JAY enrolled", "Pre-authorization required"],
                    restrictions={
                        "age_limit": {"min": 30, "max": 75}
                    }
                )
            ],
            related_benefits=[],
            total_coverage=155000.0,
            eligibility_requirements=["PM-JAY enrolled"]
        )
        
        # Test with eligible patient
        patient_data = {
            "age": 55,
            "gender": "male",
            "pmjay_enrolled": True,
            "coverage_status": "active"
        }
        
        print(f"\nValidating eligibility for patient:")
        print(f"  Age: {patient_data['age']}")
        print(f"  Gender: {patient_data['gender']}")
        print(f"  PM-JAY Enrolled: {patient_data['pmjay_enrolled']}")
        
        result = await validator.validate_eligibility(
            patient_id="ABHA123456789",
            benefits=sample_benefits,
            patient_data=patient_data
        )
        
        print(f"\nResults:")
        print(f"  Eligible benefits: {len(result.eligible_benefits)}")
        print(f"  Ineligible benefits: {len(result.ineligible_benefits)}")
        print(f"  Total eligible coverage: ₹{result.total_eligible_coverage:,.0f}")
        
        if result.eligible_benefits:
            print(f"\nEligible Benefits:")
            for benefit in result.eligible_benefits:
                print(f"  ✓ {benefit.procedure_name} (₹{benefit.package_rate:,.0f})")
        
        if result.ineligible_benefits:
            print(f"\nIneligible Benefits:")
            for item in result.ineligible_benefits:
                benefit = item['benefit']
                reasons = item['reasons']
                print(f"  ✗ {benefit.procedure_name}")
                for reason in reasons:
                    print(f"    - {reason}")
        
        print("\n✓ Test passed!")
        return True
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_similar_procedures():
    """Test similar procedures search functionality."""
    print("\n" + "="*60)
    print("Test 3: Similar Procedures Search")
    print("="*60)
    
    try:
        # Initialize services
        opensearch = OpenSearchService()
        matcher = BenefitMatcher(opensearch)
        
        # Search for similar procedures
        procedure_name = "Knee Replacement Surgery"
        
        print(f"\nSearching for procedures similar to: '{procedure_name}'")
        
        alternatives = await matcher.get_similar_procedures(procedure_name)
        
        print(f"\nResults:")
        print(f"  Found {len(alternatives.alternatives)} similar procedures")
        
        if alternatives.alternatives:
            print(f"\nTop Similar Procedures:")
            for i, alt in enumerate(alternatives.alternatives[:5], 1):
                similarity_pct = int(alt.similarity_score * 100)
                print(f"  {i}. {alt.procedure_name} (Similarity: {similarity_pct}%)")
                print(f"     Package Rate: ₹{alt.package_rate:,.0f}")
                print(f"     Hospital Tier: {alt.hospital_tier}")
        
        print("\n✓ Test passed!")
        return True
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("Scheme Sarthi MCP Server - Test Suite")
    print("="*60)
    
    results = []
    
    # Test 1: Benefit Search
    results.append(await test_benefit_search())
    
    # Test 2: Eligibility Validation
    results.append(await test_eligibility_validation())
    
    # Test 3: Similar Procedures
    results.append(await test_similar_procedures())
    
    # Summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    passed = sum(results)
    total = len(results)
    print(f"Passed: {passed}/{total}")
    
    if passed == total:
        print("\n✓ All tests passed!")
        return 0
    else:
        print(f"\n✗ {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
