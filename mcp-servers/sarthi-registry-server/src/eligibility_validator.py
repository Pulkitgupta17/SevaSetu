"""Eligibility validation service for PM-JAY benefits."""

from typing import List, Dict, Any, Optional
from .models import Benefit, BenefitMatches, EligibilityResult


class EligibilityValidator:
    """Service for validating patient eligibility for PM-JAY benefits."""
    
    def __init__(self):
        """Initialize eligibility validator."""
        pass
    
    async def validate_eligibility(
        self,
        patient_id: str,
        benefits: BenefitMatches,
        patient_data: Optional[Dict[str, Any]] = None
    ) -> EligibilityResult:
        """Validate patient eligibility for benefits.
        
        Args:
            patient_id: Patient identifier (ABHA ID)
            benefits: Benefit matches to validate
            patient_data: Optional patient demographic and clinical data
            
        Returns:
            EligibilityResult with eligible and ineligible benefits
        """
        eligible_benefits: List[Benefit] = []
        ineligible_benefits: List[Dict[str, Any]] = []
        validation_notes: List[str] = []
        
        # Combine all benefits to validate
        all_benefits = benefits.direct_matches + benefits.related_benefits
        
        for benefit in all_benefits:
            # Check eligibility criteria
            is_eligible, reasons = self._check_benefit_eligibility(
                benefit,
                patient_data
            )
            
            if is_eligible:
                eligible_benefits.append(benefit)
            else:
                ineligible_benefits.append({
                    "benefit": benefit,
                    "reasons": reasons
                })
        
        # Calculate total eligible coverage
        total_eligible_coverage = sum(b.package_rate for b in eligible_benefits)
        
        # Add validation notes
        if not patient_data:
            validation_notes.append(
                "Patient data not provided. Eligibility validation is limited to benefit-level criteria only."
            )
        
        if not eligible_benefits:
            validation_notes.append(
                "No eligible benefits found. Patient may not meet eligibility criteria or benefits may require additional verification."
            )
        
        return EligibilityResult(
            patient_id=patient_id,
            eligible_benefits=eligible_benefits,
            ineligible_benefits=ineligible_benefits,
            total_eligible_coverage=total_eligible_coverage,
            validation_notes=validation_notes
        )
    
    def _check_benefit_eligibility(
        self,
        benefit: Benefit,
        patient_data: Optional[Dict[str, Any]]
    ) -> tuple[bool, List[str]]:
        """Check if patient is eligible for a specific benefit.
        
        Args:
            benefit: Benefit to check
            patient_data: Patient demographic and clinical data
            
        Returns:
            Tuple of (is_eligible, list of reasons if ineligible)
        """
        reasons: List[str] = []
        
        # If no patient data, assume eligible (will be verified later)
        if not patient_data:
            return True, []
        
        # Check age restrictions
        if benefit.restrictions and 'age_limit' in benefit.restrictions:
            age_limit = benefit.restrictions['age_limit']
            patient_age = patient_data.get('age')
            
            if patient_age is not None:
                min_age = age_limit.get('min', 0)
                max_age = age_limit.get('max', 150)
                
                if patient_age < min_age:
                    reasons.append(f"Patient age ({patient_age}) below minimum ({min_age})")
                elif patient_age > max_age:
                    reasons.append(f"Patient age ({patient_age}) above maximum ({max_age})")
        
        # Check gender restrictions
        if benefit.restrictions and 'gender_specific' in benefit.restrictions:
            required_gender = benefit.restrictions['gender_specific']
            patient_gender = patient_data.get('gender')
            
            if patient_gender and patient_gender.lower() != required_gender.lower():
                reasons.append(f"Benefit requires gender: {required_gender}")
        
        # Check special conditions
        if benefit.restrictions and 'special_conditions' in benefit.restrictions:
            special_conditions = benefit.restrictions['special_conditions']
            patient_conditions = patient_data.get('conditions', [])
            
            # Check if patient meets any special condition requirements
            for condition in special_conditions:
                if condition not in patient_conditions:
                    reasons.append(f"Missing required condition: {condition}")
        
        # Check PM-JAY enrollment status
        is_pmjay_enrolled = patient_data.get('pmjay_enrolled', True)
        if not is_pmjay_enrolled:
            reasons.append("Patient not enrolled in PM-JAY scheme")
        
        # Check if patient has active coverage
        coverage_status = patient_data.get('coverage_status', 'active')
        if coverage_status != 'active':
            reasons.append(f"Coverage status is {coverage_status}, not active")
        
        # Determine eligibility
        is_eligible = len(reasons) == 0
        
        return is_eligible, reasons
