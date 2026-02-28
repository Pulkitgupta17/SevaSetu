"""Script to load sample PM-JAY benefit data into OpenSearch."""

import asyncio
import json
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.opensearch_service import OpenSearchService
from src.models import Benefit


# Sample PM-JAY benefits data
SAMPLE_BENEFITS = [
    {
        "package_code": "CABG001",
        "package_name": "Coronary Artery Bypass Grafting",
        "procedure_code": "CABG001",
        "procedure_name": "CABG",
        "package_rate": 150000,
        "pre_auth_required": True,
        "follow_up_days": 30,
        "hospital_tier": "tertiary",
        "specialty": "Cardiology",
        "eligibility_criteria": ["PM-JAY enrolled", "Age 18-80"],
        "icd10_mapping": ["I25.1", "I25.5", "I25.10"],
        "snomed_mapping": ["414024009"],
        "restrictions": {
            "age_limit": {"min": 18, "max": 80}
        }
    },
    {
        "package_code": "DM001",
        "package_name": "Diabetes Management Package",
        "procedure_code": "DM001",
        "procedure_name": "Diabetes Management",
        "package_rate": 25000,
        "pre_auth_required": False,
        "follow_up_days": 90,
        "hospital_tier": "secondary",
        "specialty": "Endocrinology",
        "eligibility_criteria": ["PM-JAY enrolled", "Diagnosed diabetes"],
        "icd10_mapping": ["E11.9", "E11.65", "E10.9"],
        "snomed_mapping": ["44054006"],
        "restrictions": {}
    },
    {
        "package_code": "HTN001",
        "package_name": "Hypertension Management",
        "procedure_code": "HTN001",
        "procedure_name": "Hypertension Treatment",
        "package_rate": 15000,
        "pre_auth_required": False,
        "follow_up_days": 60,
        "hospital_tier": "primary",
        "specialty": "General Medicine",
        "eligibility_criteria": ["PM-JAY enrolled"],
        "icd10_mapping": ["I10", "I11.9"],
        "snomed_mapping": ["38341003"],
        "restrictions": {}
    },
    {
        "package_code": "ANGIO001",
        "package_name": "Coronary Angioplasty with Stent",
        "procedure_code": "ANGIO001",
        "procedure_name": "Angioplasty",
        "package_rate": 120000,
        "pre_auth_required": True,
        "follow_up_days": 30,
        "hospital_tier": "tertiary",
        "specialty": "Cardiology",
        "eligibility_criteria": ["PM-JAY enrolled", "Age 18+"],
        "icd10_mapping": ["I25.1", "I20.0"],
        "snomed_mapping": ["11101003"],
        "restrictions": {
            "age_limit": {"min": 18, "max": 85}
        },
        "implant_data": {
            "implant_code": "STENT001",
            "implant_rate": 50000
        }
    },
    {
        "package_code": "CATARACT001",
        "package_name": "Cataract Surgery",
        "procedure_code": "CATARACT001",
        "procedure_name": "Cataract Removal",
        "package_rate": 12000,
        "pre_auth_required": False,
        "follow_up_days": 14,
        "hospital_tier": "secondary",
        "specialty": "Ophthalmology",
        "eligibility_criteria": ["PM-JAY enrolled", "Age 40+"],
        "icd10_mapping": ["H25.9", "H26.9"],
        "snomed_mapping": ["193570009"],
        "restrictions": {
            "age_limit": {"min": 40, "max": 100}
        }
    },
    {
        "package_code": "KNEE001",
        "package_name": "Total Knee Replacement",
        "procedure_code": "KNEE001",
        "procedure_name": "Knee Replacement",
        "package_rate": 180000,
        "pre_auth_required": True,
        "follow_up_days": 45,
        "hospital_tier": "tertiary",
        "specialty": "Orthopedics",
        "eligibility_criteria": ["PM-JAY enrolled", "Age 50+", "Severe arthritis"],
        "icd10_mapping": ["M17.0", "M17.1"],
        "snomed_mapping": ["609588000"],
        "restrictions": {
            "age_limit": {"min": 50, "max": 85}
        },
        "implant_data": {
            "implant_code": "KNEE_IMPLANT001",
            "implant_rate": 80000
        }
    },
    {
        "package_code": "APPENDIX001",
        "package_name": "Appendectomy",
        "procedure_code": "APPENDIX001",
        "procedure_name": "Appendix Removal",
        "package_rate": 35000,
        "pre_auth_required": False,
        "follow_up_days": 7,
        "hospital_tier": "secondary",
        "specialty": "General Surgery",
        "eligibility_criteria": ["PM-JAY enrolled"],
        "icd10_mapping": ["K35.80", "K35.89"],
        "snomed_mapping": ["74400008"],
        "restrictions": {}
    },
    {
        "package_code": "DIALYSIS001",
        "package_name": "Hemodialysis Package",
        "procedure_code": "DIALYSIS001",
        "procedure_name": "Hemodialysis",
        "package_rate": 3000,
        "pre_auth_required": False,
        "follow_up_days": 2,
        "hospital_tier": "secondary",
        "specialty": "Nephrology",
        "eligibility_criteria": ["PM-JAY enrolled", "Chronic kidney disease"],
        "icd10_mapping": ["N18.5", "N18.6"],
        "snomed_mapping": ["236434000"],
        "restrictions": {}
    },
    {
        "package_code": "CHEMO001",
        "package_name": "Chemotherapy Cycle",
        "procedure_code": "CHEMO001",
        "procedure_name": "Chemotherapy",
        "package_rate": 50000,
        "pre_auth_required": True,
        "follow_up_days": 21,
        "hospital_tier": "tertiary",
        "specialty": "Oncology",
        "eligibility_criteria": ["PM-JAY enrolled", "Cancer diagnosis"],
        "icd10_mapping": ["C50.9", "C34.90", "C18.9"],
        "snomed_mapping": ["367336001"],
        "restrictions": {}
    },
    {
        "package_code": "DELIVERY001",
        "package_name": "Normal Delivery",
        "procedure_code": "DELIVERY001",
        "procedure_name": "Normal Vaginal Delivery",
        "package_rate": 8000,
        "pre_auth_required": False,
        "follow_up_days": 7,
        "hospital_tier": "primary",
        "specialty": "Obstetrics",
        "eligibility_criteria": ["PM-JAY enrolled", "Pregnant woman"],
        "icd10_mapping": ["O80"],
        "snomed_mapping": ["177184002"],
        "restrictions": {
            "gender_specific": "female",
            "age_limit": {"min": 15, "max": 50}
        }
    }
]


async def load_sample_data():
    """Load sample PM-JAY benefit data into OpenSearch."""
    print("Initializing OpenSearch service...")
    
    try:
        service = OpenSearchService(
            region_name=os.getenv("AWS_REGION", "us-east-1"),
            index_name=os.getenv("OPENSEARCH_INDEX", "pmjay-benefits")
        )
        
        print(f"Ensuring index '{service.index_name}' exists...")
        await service.ensure_index_exists()
        print("✓ Index ready")
        
        print(f"\nLoading {len(SAMPLE_BENEFITS)} sample benefits...")
        
        for i, benefit_data in enumerate(SAMPLE_BENEFITS, 1):
            benefit = Benefit(**benefit_data)
            print(f"  [{i}/{len(SAMPLE_BENEFITS)}] Indexing: {benefit.procedure_name}...", end=" ")
            
            try:
                await service.index_benefit(benefit)
                print("✓")
            except Exception as e:
                print(f"✗ Error: {e}")
        
        print(f"\n✓ Successfully loaded {len(SAMPLE_BENEFITS)} benefits into OpenSearch")
        print(f"\nIndex: {service.index_name}")
        print(f"Endpoint: {service.endpoint}")
        
    except Exception as e:
        print(f"\n✗ Error loading data: {e}")
        sys.exit(1)


async def verify_data():
    """Verify loaded data by performing a test search."""
    print("\n" + "="*60)
    print("Verifying data with test search...")
    print("="*60)
    
    try:
        service = OpenSearchService(
            region_name=os.getenv("AWS_REGION", "us-east-1"),
            index_name=os.getenv("OPENSEARCH_INDEX", "pmjay-benefits")
        )
        
        # Test search with ICD-10 code for diabetes
        from src.models import MedicalCodes
        
        test_codes = MedicalCodes(
            icd10_codes=["E11.9"],  # Diabetes
            snomed_codes=[],
            procedure_codes=[]
        )
        
        print(f"\nTest Query: ICD-10 code E11.9 (Diabetes)")
        results = await service.search_benefits_by_codes(test_codes)
        
        direct_matches = results['direct_matches']
        print(f"\nDirect Matches: {len(direct_matches)}")
        
        for benefit in direct_matches:
            print(f"  - {benefit.procedure_name} (₹{benefit.package_rate:,.0f})")
        
        if direct_matches:
            print("\n✓ Data verification successful!")
        else:
            print("\n⚠ Warning: No matches found. Data may not be indexed correctly.")
        
    except Exception as e:
        print(f"\n✗ Verification error: {e}")


def main():
    """Main entry point."""
    print("="*60)
    print("PM-JAY Benefit Registry - Sample Data Loader")
    print("="*60)
    
    # Check environment variables
    if not os.getenv("OPENSEARCH_ENDPOINT"):
        print("\n✗ Error: OPENSEARCH_ENDPOINT environment variable not set")
        print("\nPlease set the following environment variables:")
        print("  - OPENSEARCH_ENDPOINT")
        print("  - AWS_REGION (optional, defaults to us-east-1)")
        print("  - OPENSEARCH_INDEX (optional, defaults to pmjay-benefits)")
        sys.exit(1)
    
    # Load data
    asyncio.run(load_sample_data())
    
    # Verify data
    asyncio.run(verify_data())


if __name__ == "__main__":
    main()
