"""Amazon Comprehend Medical integration for clinical entity extraction."""

import boto3
from typing import Dict, List, Optional
from botocore.exceptions import ClientError

from .models import (
    ClinicalEntities,
    Medication,
    Diagnosis,
    Procedure,
    Dosage,
    Instruction
)
from .medical_code_mapper import MedicalCodeMapper


class ComprehendMedicalService:
    """Service for extracting clinical entities using Amazon Comprehend Medical."""
    
    def __init__(self, region_name: str = "us-east-1"):
        """Initialize Comprehend Medical service.
        
        Args:
            region_name: AWS region for Comprehend Medical service
        """
        self.comprehend_medical_client = boto3.client(
            'comprehendmedical', 
            region_name=region_name
        )
        
        # Indian medical terminology mappings
        self.indian_drug_mappings = self._load_indian_drug_mappings()
        self.indian_medical_terms = self._load_indian_medical_terms()
        
        # Initialize medical code mapper
        self.code_mapper = MedicalCodeMapper()
    
    def _load_indian_drug_mappings(self) -> Dict[str, str]:
        """Load mappings for common Indian drug names to generic names.
        
        Returns:
            Dictionary mapping Indian brand names to generic names
        """
        # Common Indian pharmaceutical brands
        return {
            # Antibiotics
            "augmentin": "amoxicillin-clavulanate",
            "azithral": "azithromycin",
            "cifran": "ciprofloxacin",
            "taxim": "cefixime",
            "monocef": "ceftriaxone",
            
            # Pain/Fever
            "crocin": "paracetamol",
            "dolo": "paracetamol",
            "combiflam": "ibuprofen-paracetamol",
            "brufen": "ibuprofen",
            "voveran": "diclofenac",
            
            # Diabetes
            "glycomet": "metformin",
            "januvia": "sitagliptin",
            "amaryl": "glimepiride",
            "gluconorm": "glimepiride",
            
            # Hypertension
            "telma": "telmisartan",
            "amlong": "amlodipine",
            "stamlo": "amlodipine",
            "metolar": "metoprolol",
            "concor": "bisoprolol",
            
            # Gastric
            "pan": "pantoprazole",
            "rablet": "rabeprazole",
            "omez": "omeprazole",
            "gelusil": "antacid",
            
            # Respiratory
            "asthalin": "salbutamol",
            "budecort": "budesonide",
            "levolin": "levosalbutamol",
            
            # Vitamins
            "becosules": "vitamin-b-complex",
            "shelcal": "calcium-vitamin-d3",
            "zincovit": "multivitamin-zinc"
        }
    
    def _load_indian_medical_terms(self) -> Dict[str, Dict[str, str]]:
        """Load common Indian medical terminology and their standardized forms.
        
        Returns:
            Dictionary of medical terms with standardized names and codes
        """
        return {
            # Common conditions in Indian context
            "typhoid": {
                "standard": "Typhoid fever",
                "icd10": "A01.0",
                "snomed": "4834000"
            },
            "dengue": {
                "standard": "Dengue fever",
                "icd10": "A90",
                "snomed": "38362002"
            },
            "malaria": {
                "standard": "Malaria",
                "icd10": "B54",
                "snomed": "61462000"
            },
            "jaundice": {
                "standard": "Jaundice",
                "icd10": "R17",
                "snomed": "18165001"
            },
            "tb": {
                "standard": "Tuberculosis",
                "icd10": "A15.9",
                "snomed": "56717001"
            },
            "sugar": {
                "standard": "Diabetes mellitus",
                "icd10": "E11.9",
                "snomed": "44054006"
            },
            "bp": {
                "standard": "Hypertension",
                "icd10": "I10",
                "snomed": "38341003"
            },
            "gastric": {
                "standard": "Gastritis",
                "icd10": "K29.7",
                "snomed": "4556007"
            }
        }
    
    async def extract_entities(self, text: str) -> ClinicalEntities:
        """Extract clinical entities from medical text.
        
        Args:
            text: Medical text to analyze
            
        Returns:
            ClinicalEntities with extracted medications, diagnoses, procedures, etc.
            
        Raises:
            Exception: If Comprehend Medical API call fails
        """
        try:
            # Call Comprehend Medical to detect entities
            response = self.comprehend_medical_client.detect_entities_v2(Text=text)
            
            # Process entities and enhance with Indian medical terminology
            entities = self._process_comprehend_response(response, text)
            
            return entities
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            raise Exception(
                f"Comprehend Medical error ({error_code}): {error_message}"
            )
    
    def _process_comprehend_response(
        self, 
        response: Dict, 
        original_text: str
    ) -> ClinicalEntities:
        """Process Comprehend Medical response into structured entities.
        
        Args:
            response: Comprehend Medical API response
            original_text: Original input text for context
            
        Returns:
            ClinicalEntities with all extracted information
        """
        entities_data = response.get('Entities', [])
        
        medications: List[Medication] = []
        diagnoses: List[Diagnosis] = []
        procedures: List[Procedure] = []
        dosages: List[Dosage] = []
        instructions: List[Instruction] = []
        
        # Track medication-dosage relationships
        medication_dosage_map: Dict[str, List[Dict]] = {}
        
        for entity in entities_data:
            entity_type = entity.get('Type')
            entity_text = entity.get('Text', '').strip()
            confidence = entity.get('Score', 0.0)
            category = entity.get('Category', '')
            
            if not entity_text:
                continue
            
            # Process based on entity type (Type takes precedence over Category)
            if entity_type == 'MEDICATION':
                medication = self._process_medication(entity, entity_text, confidence)
                medications.append(medication)
                
                # Track for dosage linking
                medication_dosage_map[entity_text.lower()] = []
            
            elif entity_type == 'DX_NAME' or (entity_type == 'MEDICAL_CONDITION' and category == 'MEDICAL_CONDITION'):
                diagnosis = self._process_diagnosis(entity, entity_text, confidence)
                diagnoses.append(diagnosis)
            
            elif entity_type == 'PROCEDURE_NAME' or (entity_type == 'TEST_TREATMENT_PROCEDURE' and category == 'TEST_TREATMENT_PROCEDURE'):
                procedure = self._process_procedure(entity, entity_text, confidence)
                procedures.append(procedure)
            
            elif entity_type in ['DOSAGE', 'STRENGTH', 'FREQUENCY', 'DURATION']:
                # Store dosage information for later linking
                dosage_info = {
                    'type': entity_type,
                    'text': entity_text,
                    'confidence': confidence
                }
                
                # Try to link to nearby medication
                linked_med = self._find_related_medication(
                    entity, 
                    medications, 
                    original_text
                )
                if linked_med:
                    medication_dosage_map.setdefault(
                        linked_med.lower(), 
                        []
                    ).append(dosage_info)
        
        # Create dosage objects from collected information
        dosages = self._create_dosage_objects(medication_dosage_map)
        
        # Extract instructions from text
        instructions = self._extract_instructions(original_text)
        
        return ClinicalEntities(
            medications=medications,
            diagnoses=diagnoses,
            procedures=procedures,
            dosages=dosages,
            instructions=instructions
        )
    
    def _process_medication(
        self, 
        entity: Dict, 
        text: str, 
        confidence: float
    ) -> Medication:
        """Process a medication entity with Indian drug name support.
        
        Args:
            entity: Comprehend Medical entity data
            text: Medication text
            confidence: Confidence score
            
        Returns:
            Medication object with generic name and codes
        """
        text_lower = text.lower()
        
        # Check for Indian brand name mapping
        generic_name = self.indian_drug_mappings.get(text_lower)
        
        # Extract attributes from Comprehend Medical
        attributes = entity.get('Attributes', [])
        for attr in attributes:
            if attr.get('Type') == 'GENERIC_NAME':
                generic_name = attr.get('Text', generic_name)
        
        # Map medication to codes using the code mapper
        mapping_result = self.code_mapper.map_medication(text, confidence)
        
        # Extract ICD-10 and SNOMED codes from mapping result
        icd10_code = mapping_result.icd10_codes[0].code if mapping_result.icd10_codes else None
        snomed_code = mapping_result.snomed_codes[0].code if mapping_result.snomed_codes else None
        
        return Medication(
            name=text,
            generic_name=generic_name,
            confidence=confidence,
            icd10_code=icd10_code,
            snomed_code=snomed_code
        )
    
    def _process_diagnosis(
        self, 
        entity: Dict, 
        text: str, 
        confidence: float
    ) -> Diagnosis:
        """Process a diagnosis entity with Indian medical terminology support.
        
        Args:
            entity: Comprehend Medical entity data
            text: Diagnosis text
            confidence: Confidence score
            
        Returns:
            Diagnosis object with standardized codes
        """
        text_lower = text.lower()
        
        # Check for Indian medical terminology
        standard_name = text
        
        if text_lower in self.indian_medical_terms:
            term_info = self.indian_medical_terms[text_lower]
            standard_name = term_info.get('standard', text)
        
        # Map diagnosis to codes using the code mapper
        mapping_result = self.code_mapper.map_diagnosis(standard_name, confidence)
        
        # Extract ICD-10 and SNOMED codes from mapping result
        icd10_code = mapping_result.icd10_codes[0].code if mapping_result.icd10_codes else None
        snomed_code = mapping_result.snomed_codes[0].code if mapping_result.snomed_codes else None
        
        return Diagnosis(
            name=standard_name,
            confidence=confidence,
            icd10_code=icd10_code,
            snomed_code=snomed_code
        )
    
    def _process_procedure(
        self, 
        entity: Dict, 
        text: str, 
        confidence: float
    ) -> Procedure:
        """Process a procedure entity.
        
        Args:
            entity: Comprehend Medical entity data
            text: Procedure text
            confidence: Confidence score
            
        Returns:
            Procedure object
        """
        # Map procedure to codes using the code mapper
        mapping_result = self.code_mapper.map_procedure(text, confidence)
        
        # Extract procedure code from mapping result (prefer ICD-10, fallback to SNOMED)
        procedure_code = None
        if mapping_result.icd10_codes:
            procedure_code = mapping_result.icd10_codes[0].code
        elif mapping_result.snomed_codes:
            procedure_code = mapping_result.snomed_codes[0].code
        
        return Procedure(
            name=text,
            confidence=confidence,
            procedure_code=procedure_code
        )
    
    def _find_related_medication(
        self, 
        dosage_entity: Dict, 
        medications: List[Medication],
        original_text: str
    ) -> Optional[str]:
        """Find the medication related to a dosage entity.
        
        Args:
            dosage_entity: Dosage entity from Comprehend Medical
            medications: List of extracted medications
            original_text: Original text for context
            
        Returns:
            Medication name if found, None otherwise
        """
        # Get position of dosage entity
        begin_offset = dosage_entity.get('BeginOffset', 0)
        
        # Find closest medication before this dosage
        closest_med = None
        min_distance = float('inf')
        
        for med in medications:
            # Simple heuristic: find medication mentioned before dosage
            med_pos = original_text.lower().find(med.name.lower())
            if med_pos != -1 and med_pos < begin_offset:
                distance = begin_offset - med_pos
                if distance < min_distance:
                    min_distance = distance
                    closest_med = med.name
        
        return closest_med
    
    def _create_dosage_objects(
        self, 
        medication_dosage_map: Dict[str, List[Dict]]
    ) -> List[Dosage]:
        """Create Dosage objects from collected dosage information.
        
        Args:
            medication_dosage_map: Map of medications to their dosage info
            
        Returns:
            List of Dosage objects
        """
        dosages: List[Dosage] = []
        
        for medication, dosage_infos in medication_dosage_map.items():
            if not dosage_infos:
                continue
            
            # Aggregate dosage information
            amount = ""
            frequency = ""
            confidence_scores = []
            
            for info in dosage_infos:
                dosage_type = info['type']
                text = info['text']
                confidence_scores.append(info['confidence'])
                
                if dosage_type in ['DOSAGE', 'STRENGTH']:
                    amount = text if not amount else f"{amount} {text}"
                elif dosage_type == 'FREQUENCY':
                    frequency = text
                elif dosage_type == 'DURATION':
                    frequency = f"{frequency} for {text}" if frequency else f"for {text}"
            
            if amount or frequency:
                avg_confidence = (
                    sum(confidence_scores) / len(confidence_scores)
                    if confidence_scores else 0.0
                )
                
                dosages.append(Dosage(
                    medication=medication,
                    amount=amount or "as prescribed",
                    frequency=frequency or "as directed",
                    confidence=avg_confidence
                ))
        
        return dosages
    
    def _extract_instructions(self, text: str) -> List[Instruction]:
        """Extract medical instructions from text.
        
        Args:
            text: Medical text
            
        Returns:
            List of Instruction objects
        """
        instructions: List[Instruction] = []
        
        # Common instruction patterns
        instruction_patterns = {
            'dietary': [
                'avoid', 'diet', 'food', 'eat', 'drink', 'water',
                'liquid', 'meal', 'fasting', 'empty stomach'
            ],
            'activity': [
                'rest', 'exercise', 'walk', 'activity', 'bed rest',
                'avoid strain', 'physical'
            ],
            'medication': [
                'take', 'apply', 'use', 'continue', 'stop',
                'before', 'after', 'with', 'without'
            ],
            'follow-up': [
                'follow up', 'review', 'visit', 'consult',
                'check', 'test', 'report'
            ]
        }
        
        # Split text into sentences
        sentences = text.split('.')
        
        for sentence in sentences:
            sentence = sentence.strip().lower()
            if not sentence:
                continue
            
            # Check for instruction patterns
            for category, keywords in instruction_patterns.items():
                if any(keyword in sentence for keyword in keywords):
                    instructions.append(Instruction(
                        text=sentence,
                        category=category,
                        confidence=0.8  # Heuristic-based confidence
                    ))
                    break
        
        return instructions
