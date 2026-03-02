/**
 * FHIR Condition resource for extracted diagnoses
 * Includes ICD-10 and SNOMED codes with extraction confidence
 */

import { Condition, Reference, CodeableConcept, Extension } from 'fhir/r4';

export interface ExtractionConfidenceExtension extends Extension {
  url: 'extraction-confidence';
  valueDecimal: number; // 0.0 - 1.0
}

export interface ExtractedCondition extends Condition {
  resourceType: 'Condition';
  id?: string;
  meta?: {
    profile: ['https://nrces.in/ndhm/fhir/r4/StructureDefinition/Condition'];
    versionId?: string;
    lastUpdated?: string;
  };
  clinicalStatus?: {
    coding: [
      {
        system: 'http://terminology.hl7.org/CodeSystem/condition-clinical';
        code: 'active' | 'recurrence' | 'relapse' | 'inactive' | 'remission' | 'resolved';
      }
    ];
  };
  verificationStatus?: {
    coding: [
      {
        system: 'http://terminology.hl7.org/CodeSystem/condition-ver-status';
        code: 'unconfirmed' | 'provisional' | 'differential' | 'confirmed' | 'refuted' | 'entered-in-error';
      }
    ];
  };
  code: {
    coding: [
      {
        system: 'http://hl7.org/fhir/sid/icd-10';
        code: string;
        display: string;
      },
      {
        system: 'http://snomed.info/sct';
        code: string;
        display: string;
      }
    ];
    text?: string;
  };
  subject: Reference; // Reference to Patient
  onsetDateTime?: string;
  recordedDate?: string;
  recorder?: Reference; // Reference to Practitioner
  extension?: ExtractionConfidenceExtension[];
}

/**
 * Create a new Extracted Condition resource
 */
export function createExtractedCondition(params: {
  patientReference: string; // e.g., "Patient/123"
  icd10Code: string;
  icd10Display: string;
  snomedCode: string;
  snomedDisplay: string;
  conditionText?: string;
  confidence: number; // 0.0 - 1.0
  onsetDate?: string;
  recordedBy?: string; // Practitioner ID
  clinicalStatus?: 'active' | 'inactive' | 'resolved';
  verificationStatus?: 'unconfirmed' | 'provisional' | 'confirmed';
}): ExtractedCondition {
  const condition: ExtractedCondition = {
    resourceType: 'Condition',
    meta: {
      profile: ['https://nrces.in/ndhm/fhir/r4/StructureDefinition/Condition']
    },
    clinicalStatus: {
      coding: [
        {
          system: 'http://terminology.hl7.org/CodeSystem/condition-clinical',
          code: params.clinicalStatus || 'active'
        }
      ]
    },
    verificationStatus: {
      coding: [
        {
          system: 'http://terminology.hl7.org/CodeSystem/condition-ver-status',
          code: params.verificationStatus || 'unconfirmed'
        }
      ]
    },
    code: {
      coding: [
        {
          system: 'http://hl7.org/fhir/sid/icd-10',
          code: params.icd10Code,
          display: params.icd10Display
        },
        {
          system: 'http://snomed.info/sct',
          code: params.snomedCode,
          display: params.snomedDisplay
        }
      ],
      text: params.conditionText
    },
    subject: {
      reference: params.patientReference
    },
    recordedDate: new Date().toISOString(),
    extension: [
      {
        url: 'extraction-confidence',
        valueDecimal: params.confidence
      }
    ]
  };

  // Add onset date if provided
  if (params.onsetDate) {
    condition.onsetDateTime = params.onsetDate;
  }

  // Add recorder if provided
  if (params.recordedBy) {
    condition.recorder = {
      reference: `Practitioner/${params.recordedBy}`,
      display: 'ASHA Worker'
    };
  }

  return condition;
}

/**
 * Validate ICD-10 code format
 */
export function validateICD10Code(code: string): boolean {
  // ICD-10 codes are alphanumeric, typically 3-7 characters
  return /^[A-Z]\d{2}(\.\d{1,4})?$/.test(code);
}

/**
 * Validate SNOMED CT code format
 */
export function validateSNOMEDCode(code: string): boolean {
  // SNOMED codes are numeric, typically 6-18 digits
  return /^\d{6,18}$/.test(code);
}

/**
 * Validate confidence score
 */
export function validateConfidence(confidence: number): boolean {
  return confidence >= 0.0 && confidence <= 1.0;
}
