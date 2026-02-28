"""Medical code mapping service for ICD-10 and SNOMED codes."""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import re


@dataclass
class MedicalCode:
    """Represents a medical code with its system and description."""
    code: str
    system: str  # 'ICD-10' or 'SNOMED'
    description: str
    confidence: float = 1.0


@dataclass
class CodeMappingResult:
    """Result of code mapping operation."""
    entity_name: str
    entity_type: str  # 'medication', 'diagnosis', 'procedure'
    icd10_codes: List[MedicalCode]
    snomed_codes: List[MedicalCode]
    mapping_confidence: float
    notes: List[str]


class MedicalCodeMapper:
    """Service for mapping clinical entities to ICD-10 and SNOMED codes."""
    
    def __init__(self):
        """Initialize the medical code mapper with comprehensive code databases."""
        self.diagnosis_codes = self._load_diagnosis_codes()
        self.medication_codes = self._load_medication_codes()
        self.procedure_codes = self._load_procedure_codes()
        
    def _load_diagnosis_codes(self) -> Dict[str, Dict[str, any]]:
        """Load comprehensive diagnosis code mappings.
        
        Returns:
            Dictionary mapping diagnosis names to their codes
        """
        return {
            # Common Indian medical conditions with ICD-10 and SNOMED codes
            "typhoid fever": {
                "icd10": [("A01.0", "Typhoid fever", 1.0)],
                "snomed": [("4834000", "Typhoid fever", 1.0)]
            },
            "dengue fever": {
                "icd10": [("A90", "Dengue fever", 1.0)],
                "snomed": [("38362002", "Dengue fever", 1.0)]
            },
            "malaria": {
                "icd10": [("B54", "Malaria, unspecified", 1.0), ("B50.9", "Plasmodium falciparum malaria", 0.8)],
                "snomed": [("61462000", "Malaria", 1.0)]
            },
            "tuberculosis": {
                "icd10": [("A15.9", "Respiratory tuberculosis unspecified", 1.0), ("A16.9", "Respiratory tuberculosis, not confirmed", 0.8)],
                "snomed": [("56717001", "Tuberculosis", 1.0)]
            },
            "tb": {
                "icd10": [("A15.9", "Respiratory tuberculosis unspecified", 1.0)],
                "snomed": [("56717001", "Tuberculosis", 1.0)]
            },
            "diabetes mellitus": {
                "icd10": [("E11.9", "Type 2 diabetes mellitus without complications", 1.0), ("E10.9", "Type 1 diabetes mellitus without complications", 0.7)],
                "snomed": [("44054006", "Diabetes mellitus type 2", 1.0), ("46635009", "Diabetes mellitus type 1", 0.7)]
            },
            "sugar": {
                "icd10": [("E11.9", "Type 2 diabetes mellitus without complications", 0.9)],
                "snomed": [("44054006", "Diabetes mellitus type 2", 0.9)]
            },
            "hypertension": {
                "icd10": [("I10", "Essential (primary) hypertension", 1.0)],
                "snomed": [("38341003", "Hypertensive disorder", 1.0)]
            },
            "bp": {
                "icd10": [("I10", "Essential (primary) hypertension", 0.8)],
                "snomed": [("38341003", "Hypertensive disorder", 0.8)]
            },
            "high blood pressure": {
                "icd10": [("I10", "Essential (primary) hypertension", 1.0)],
                "snomed": [("38341003", "Hypertensive disorder", 1.0)]
            },
            "gastritis": {
                "icd10": [("K29.7", "Gastritis, unspecified", 1.0)],
                "snomed": [("4556007", "Gastritis", 1.0)]
            },
            "gastric": {
                "icd10": [("K29.7", "Gastritis, unspecified", 0.9)],
                "snomed": [("4556007", "Gastritis", 0.9)]
            },
            "jaundice": {
                "icd10": [("R17", "Unspecified jaundice", 1.0)],
                "snomed": [("18165001", "Jaundice", 1.0)]
            },
            "anemia": {
                "icd10": [("D64.9", "Anemia, unspecified", 1.0), ("D50.9", "Iron deficiency anemia", 0.8)],
                "snomed": [("271737000", "Anemia", 1.0)]
            },
            "asthma": {
                "icd10": [("J45.9", "Asthma, unspecified", 1.0)],
                "snomed": [("195967001", "Asthma", 1.0)]
            },
            "copd": {
                "icd10": [("J44.9", "Chronic obstructive pulmonary disease, unspecified", 1.0)],
                "snomed": [("13645005", "Chronic obstructive lung disease", 1.0)]
            },
            "pneumonia": {
                "icd10": [("J18.9", "Pneumonia, unspecified organism", 1.0)],
                "snomed": [("233604007", "Pneumonia", 1.0)]
            },
            "bronchitis": {
                "icd10": [("J40", "Bronchitis, not specified as acute or chronic", 1.0)],
                "snomed": [("32398004", "Bronchitis", 1.0)]
            },
            "uti": {
                "icd10": [("N39.0", "Urinary tract infection, site not specified", 1.0)],
                "snomed": [("68566005", "Urinary tract infectious disease", 1.0)]
            },
            "urinary tract infection": {
                "icd10": [("N39.0", "Urinary tract infection, site not specified", 1.0)],
                "snomed": [("68566005", "Urinary tract infectious disease", 1.0)]
            },
            "diarrhea": {
                "icd10": [("A09", "Infectious gastroenteritis and colitis, unspecified", 1.0), ("K59.1", "Functional diarrhea", 0.7)],
                "snomed": [("62315008", "Diarrhea", 1.0)]
            },
            "fever": {
                "icd10": [("R50.9", "Fever, unspecified", 1.0)],
                "snomed": [("386661006", "Fever", 1.0)]
            },
            "headache": {
                "icd10": [("R51", "Headache", 1.0)],
                "snomed": [("25064002", "Headache", 1.0)]
            },
            "migraine": {
                "icd10": [("G43.9", "Migraine, unspecified", 1.0)],
                "snomed": [("37796009", "Migraine", 1.0)]
            },
            "arthritis": {
                "icd10": [("M19.90", "Unspecified osteoarthritis, unspecified site", 1.0)],
                "snomed": [("3723001", "Arthritis", 1.0)]
            },
            "back pain": {
                "icd10": [("M54.9", "Dorsalgia, unspecified", 1.0)],
                "snomed": [("161891005", "Backache", 1.0)]
            },
            "chest pain": {
                "icd10": [("R07.9", "Chest pain, unspecified", 1.0)],
                "snomed": [("29857009", "Chest pain", 1.0)]
            },
            "covid-19": {
                "icd10": [("U07.1", "COVID-19", 1.0)],
                "snomed": [("840539006", "Disease caused by 2019-nCoV", 1.0)]
            },
            "heart disease": {
                "icd10": [("I51.9", "Heart disease, unspecified", 1.0)],
                "snomed": [("56265001", "Heart disease", 1.0)]
            },
            "stroke": {
                "icd10": [("I64", "Stroke, not specified as hemorrhage or infarction", 1.0)],
                "snomed": [("230690007", "Cerebrovascular accident", 1.0)]
            },
            "kidney disease": {
                "icd10": [("N28.9", "Disorder of kidney and ureter, unspecified", 1.0)],
                "snomed": [("90708001", "Kidney disease", 1.0)]
            },
            "liver disease": {
                "icd10": [("K76.9", "Liver disease, unspecified", 1.0)],
                "snomed": [("235856003", "Disease of liver", 1.0)]
            }
        }
    
    def _load_medication_codes(self) -> Dict[str, Dict[str, any]]:
        """Load medication code mappings.
        
        Returns:
            Dictionary mapping medication names to their codes
        """
        return {
            # Common medications with SNOMED codes (medications typically use SNOMED)
            "paracetamol": {
                "snomed": [("387517004", "Paracetamol", 1.0)]
            },
            "acetaminophen": {
                "snomed": [("387517004", "Paracetamol", 1.0)]
            },
            "ibuprofen": {
                "snomed": [("387207008", "Ibuprofen", 1.0)]
            },
            "amoxicillin": {
                "snomed": [("372687004", "Amoxicillin", 1.0)]
            },
            "amoxicillin-clavulanate": {
                "snomed": [("392259005", "Amoxicillin + clavulanic acid", 1.0)]
            },
            "azithromycin": {
                "snomed": [("387531004", "Azithromycin", 1.0)]
            },
            "ciprofloxacin": {
                "snomed": [("387551000", "Ciprofloxacin", 1.0)]
            },
            "metformin": {
                "snomed": [("372567009", "Metformin", 1.0)]
            },
            "insulin": {
                "snomed": [("325072002", "Insulin", 1.0)]
            },
            "amlodipine": {
                "snomed": [("386864001", "Amlodipine", 1.0)]
            },
            "atenolol": {
                "snomed": [("387506000", "Atenolol", 1.0)]
            },
            "metoprolol": {
                "snomed": [("372826007", "Metoprolol", 1.0)]
            },
            "omeprazole": {
                "snomed": [("387137007", "Omeprazole", 1.0)]
            },
            "pantoprazole": {
                "snomed": [("387517004", "Pantoprazole", 1.0)]
            },
            "salbutamol": {
                "snomed": [("372897005", "Salbutamol", 1.0)]
            },
            "aspirin": {
                "snomed": [("387458008", "Aspirin", 1.0)]
            },
            "diclofenac": {
                "snomed": [("7034005", "Diclofenac", 1.0)]
            }
        }
    
    def _load_procedure_codes(self) -> Dict[str, Dict[str, any]]:
        """Load procedure code mappings.
        
        Returns:
            Dictionary mapping procedure names to their codes
        """
        return {
            # Common medical procedures with ICD-10-PCS and SNOMED codes
            "blood test": {
                "icd10": [("Z00.00", "Encounter for general adult medical examination", 0.7)],
                "snomed": [("396550006", "Blood test", 1.0)]
            },
            "x-ray": {
                "icd10": [("Z01.89", "Encounter for other specified special examinations", 0.7)],
                "snomed": [("363680008", "Radiographic imaging procedure", 1.0)]
            },
            "ultrasound": {
                "icd10": [("Z01.89", "Encounter for other specified special examinations", 0.7)],
                "snomed": [("16310003", "Ultrasonography", 1.0)]
            },
            "ct scan": {
                "icd10": [("Z01.89", "Encounter for other specified special examinations", 0.7)],
                "snomed": [("77477000", "Computerized axial tomography", 1.0)]
            },
            "mri": {
                "icd10": [("Z01.89", "Encounter for other specified special examinations", 0.7)],
                "snomed": [("113091000", "Magnetic resonance imaging", 1.0)]
            },
            "ecg": {
                "icd10": [("Z01.89", "Encounter for other specified special examinations", 0.7)],
                "snomed": [("29303009", "Electrocardiographic procedure", 1.0)]
            },
            "ekg": {
                "icd10": [("Z01.89", "Encounter for other specified special examinations", 0.7)],
                "snomed": [("29303009", "Electrocardiographic procedure", 1.0)]
            },
            "surgery": {
                "icd10": [("Z98.89", "Other specified postprocedural states", 0.5)],
                "snomed": [("387713003", "Surgical procedure", 1.0)]
            },
            "biopsy": {
                "snomed": [("86273004", "Biopsy", 1.0)]
            },
            "vaccination": {
                "icd10": [("Z23", "Encounter for immunization", 1.0)],
                "snomed": [("33879002", "Administration of vaccine", 1.0)]
            },
            "immunization": {
                "icd10": [("Z23", "Encounter for immunization", 1.0)],
                "snomed": [("33879002", "Administration of vaccine", 1.0)]
            }
        }

    def map_diagnosis(self, diagnosis_name: str, confidence: float = 1.0) -> CodeMappingResult:
        """Map a diagnosis to ICD-10 and SNOMED codes.
        
        Args:
            diagnosis_name: Name of the diagnosis
            confidence: Confidence score from entity extraction
            
        Returns:
            CodeMappingResult with mapped codes
        """
        normalized_name = self._normalize_text(diagnosis_name)
        notes = []
        
        # Try exact match first
        if normalized_name in self.diagnosis_codes:
            codes_data = self.diagnosis_codes[normalized_name]
            icd10_codes = [
                MedicalCode(code=c[0], system="ICD-10", description=c[1], confidence=c[2] * confidence)
                for c in codes_data.get("icd10", [])
            ]
            snomed_codes = [
                MedicalCode(code=c[0], system="SNOMED", description=c[1], confidence=c[2] * confidence)
                for c in codes_data.get("snomed", [])
            ]
            notes.append("Exact match found in diagnosis database")
        else:
            # Try fuzzy matching
            icd10_codes, snomed_codes, match_note = self._fuzzy_match_diagnosis(normalized_name, confidence)
            notes.append(match_note)
        
        # Calculate mapping confidence
        mapping_confidence = self._calculate_mapping_confidence(icd10_codes, snomed_codes, confidence)
        
        return CodeMappingResult(
            entity_name=diagnosis_name,
            entity_type="diagnosis",
            icd10_codes=icd10_codes,
            snomed_codes=snomed_codes,
            mapping_confidence=mapping_confidence,
            notes=notes
        )
    
    def map_medication(self, medication_name: str, confidence: float = 1.0) -> CodeMappingResult:
        """Map a medication to SNOMED codes.
        
        Args:
            medication_name: Name of the medication
            confidence: Confidence score from entity extraction
            
        Returns:
            CodeMappingResult with mapped codes
        """
        normalized_name = self._normalize_text(medication_name)
        notes = []
        
        # Try exact match first
        if normalized_name in self.medication_codes:
            codes_data = self.medication_codes[normalized_name]
            snomed_codes = [
                MedicalCode(code=c[0], system="SNOMED", description=c[1], confidence=c[2] * confidence)
                for c in codes_data.get("snomed", [])
            ]
            notes.append("Exact match found in medication database")
        else:
            # Try fuzzy matching
            snomed_codes, match_note = self._fuzzy_match_medication(normalized_name, confidence)
            notes.append(match_note)
        
        # Medications typically don't have ICD-10 codes
        icd10_codes = []
        
        # Calculate mapping confidence
        mapping_confidence = self._calculate_mapping_confidence(icd10_codes, snomed_codes, confidence)
        
        return CodeMappingResult(
            entity_name=medication_name,
            entity_type="medication",
            icd10_codes=icd10_codes,
            snomed_codes=snomed_codes,
            mapping_confidence=mapping_confidence,
            notes=notes
        )

    def map_procedure(self, procedure_name: str, confidence: float = 1.0) -> CodeMappingResult:
        """Map a procedure to ICD-10 and SNOMED codes.
        
        Args:
            procedure_name: Name of the procedure
            confidence: Confidence score from entity extraction
            
        Returns:
            CodeMappingResult with mapped codes
        """
        normalized_name = self._normalize_text(procedure_name)
        notes = []
        
        # Try exact match first
        if normalized_name in self.procedure_codes:
            codes_data = self.procedure_codes[normalized_name]
            icd10_codes = [
                MedicalCode(code=c[0], system="ICD-10", description=c[1], confidence=c[2] * confidence)
                for c in codes_data.get("icd10", [])
            ]
            snomed_codes = [
                MedicalCode(code=c[0], system="SNOMED", description=c[1], confidence=c[2] * confidence)
                for c in codes_data.get("snomed", [])
            ]
            notes.append("Exact match found in procedure database")
        else:
            # Try fuzzy matching
            icd10_codes, snomed_codes, match_note = self._fuzzy_match_procedure(normalized_name, confidence)
            notes.append(match_note)
        
        # Calculate mapping confidence
        mapping_confidence = self._calculate_mapping_confidence(icd10_codes, snomed_codes, confidence)
        
        return CodeMappingResult(
            entity_name=procedure_name,
            entity_type="procedure",
            icd10_codes=icd10_codes,
            snomed_codes=snomed_codes,
            mapping_confidence=mapping_confidence,
            notes=notes
        )
    
    def _normalize_text(self, text: str) -> str:
        """Normalize text for matching.
        
        Args:
            text: Text to normalize
            
        Returns:
            Normalized text
        """
        # Convert to lowercase
        text = text.lower().strip()
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep hyphens
        text = re.sub(r'[^\w\s-]', '', text)
        
        return text
    
    def _fuzzy_match_diagnosis(
        self, 
        normalized_name: str, 
        confidence: float
    ) -> Tuple[List[MedicalCode], List[MedicalCode], str]:
        """Perform fuzzy matching for diagnosis.
        
        Args:
            normalized_name: Normalized diagnosis name
            confidence: Base confidence score
            
        Returns:
            Tuple of (icd10_codes, snomed_codes, note)
        """
        # Try partial matching
        for key, codes_data in self.diagnosis_codes.items():
            if normalized_name in key or key in normalized_name:
                icd10_codes = [
                    MedicalCode(code=c[0], system="ICD-10", description=c[1], confidence=c[2] * confidence * 0.8)
                    for c in codes_data.get("icd10", [])
                ]
                snomed_codes = [
                    MedicalCode(code=c[0], system="SNOMED", description=c[1], confidence=c[2] * confidence * 0.8)
                    for c in codes_data.get("snomed", [])
                ]
                return icd10_codes, snomed_codes, f"Partial match found: '{key}'"
        
        return [], [], "No matching codes found in database"

    def _fuzzy_match_medication(
        self, 
        normalized_name: str, 
        confidence: float
    ) -> Tuple[List[MedicalCode], str]:
        """Perform fuzzy matching for medication.
        
        Args:
            normalized_name: Normalized medication name
            confidence: Base confidence score
            
        Returns:
            Tuple of (snomed_codes, note)
        """
        # Try partial matching
        for key, codes_data in self.medication_codes.items():
            if normalized_name in key or key in normalized_name:
                snomed_codes = [
                    MedicalCode(code=c[0], system="SNOMED", description=c[1], confidence=c[2] * confidence * 0.8)
                    for c in codes_data.get("snomed", [])
                ]
                return snomed_codes, f"Partial match found: '{key}'"
        
        return [], "No matching codes found in database"
    
    def _fuzzy_match_procedure(
        self, 
        normalized_name: str, 
        confidence: float
    ) -> Tuple[List[MedicalCode], List[MedicalCode], str]:
        """Perform fuzzy matching for procedure.
        
        Args:
            normalized_name: Normalized procedure name
            confidence: Base confidence score
            
        Returns:
            Tuple of (icd10_codes, snomed_codes, note)
        """
        # Try partial matching
        for key, codes_data in self.procedure_codes.items():
            if normalized_name in key or key in normalized_name:
                icd10_codes = [
                    MedicalCode(code=c[0], system="ICD-10", description=c[1], confidence=c[2] * confidence * 0.8)
                    for c in codes_data.get("icd10", [])
                ]
                snomed_codes = [
                    MedicalCode(code=c[0], system="SNOMED", description=c[1], confidence=c[2] * confidence * 0.8)
                    for c in codes_data.get("snomed", [])
                ]
                return icd10_codes, snomed_codes, f"Partial match found: '{key}'"
        
        return [], [], "No matching codes found in database"
    
    def _calculate_mapping_confidence(
        self, 
        icd10_codes: List[MedicalCode], 
        snomed_codes: List[MedicalCode],
        base_confidence: float
    ) -> float:
        """Calculate overall mapping confidence.
        
        Args:
            icd10_codes: List of ICD-10 codes
            snomed_codes: List of SNOMED codes
            base_confidence: Base confidence from entity extraction
            
        Returns:
            Overall mapping confidence score
        """
        if not icd10_codes and not snomed_codes:
            return 0.0
        
        # Get highest confidence from each system
        icd10_conf = max([c.confidence for c in icd10_codes], default=0.0)
        snomed_conf = max([c.confidence for c in snomed_codes], default=0.0)
        
        # Average the confidences, weighted by presence
        if icd10_codes and snomed_codes:
            return (icd10_conf + snomed_conf) / 2
        elif icd10_codes:
            return icd10_conf * 0.9  # Slight penalty for missing SNOMED
        else:
            return snomed_conf * 0.9  # Slight penalty for missing ICD-10
    
    def validate_codes(self, mapping_result: CodeMappingResult) -> Dict[str, any]:
        """Validate mapped codes for completeness and accuracy.
        
        Args:
            mapping_result: Code mapping result to validate
            
        Returns:
            Validation result dictionary
        """
        errors = []
        warnings = []
        
        # Check if codes were found
        if not mapping_result.icd10_codes and not mapping_result.snomed_codes:
            errors.append(f"No codes found for {mapping_result.entity_type}: {mapping_result.entity_name}")
        
        # Check confidence thresholds
        if mapping_result.mapping_confidence < 0.5:
            warnings.append(f"Low mapping confidence ({mapping_result.mapping_confidence:.2%}) for {mapping_result.entity_name}")
        
        # Check for entity type specific requirements
        if mapping_result.entity_type == "diagnosis":
            if not mapping_result.icd10_codes:
                warnings.append(f"Diagnosis '{mapping_result.entity_name}' missing ICD-10 code")
            if not mapping_result.snomed_codes:
                warnings.append(f"Diagnosis '{mapping_result.entity_name}' missing SNOMED code")
        
        elif mapping_result.entity_type == "medication":
            if not mapping_result.snomed_codes:
                warnings.append(f"Medication '{mapping_result.entity_name}' missing SNOMED code")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "confidence": mapping_result.mapping_confidence
        }
