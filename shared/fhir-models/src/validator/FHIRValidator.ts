/**
 * FHIR Resource Validator
 * Validates FHIR resources against ABDM specifications
 */

import Ajv, { JSONSchemaType } from 'ajv';
import { Resource } from 'fhir/r4';
import { ABDMPatient, validateABHAId } from '../models/ABDMPatient';
import { MedicalDocumentReference, isValidContentType } from '../models/MedicalDocumentReference';
import { ExtractedCondition, validateICD10Code, validateSNOMEDCode, validateConfidence } from '../models/ExtractedCondition';

export interface ValidationResult {
  valid: boolean;
  errors: ValidationError[];
}

export interface ValidationError {
  field: string;
  message: string;
  severity: 'error' | 'warning';
}

export class FHIRValidator {
  private ajv: Ajv;

  constructor() {
    this.ajv = new Ajv({ allErrors: true });
  }

  /**
   * Validate ABDM Patient resource
   */
  validatePatient(patient: ABDMPatient): ValidationResult {
    const errors: ValidationError[] = [];

    // Check resource type
    if (patient.resourceType !== 'Patient') {
      errors.push({
        field: 'resourceType',
        message: 'Resource type must be "Patient"',
        severity: 'error'
      });
    }

    // Check ABDM profile
    if (!patient.meta?.profile?.includes('https://nrces.in/ndhm/fhir/r4/StructureDefinition/Patient')) {
      errors.push({
        field: 'meta.profile',
        message: 'Patient must conform to ABDM Patient profile',
        severity: 'error'
      });
    }

    // Validate ABHA ID
    if (!patient.identifier || patient.identifier.length === 0) {
      errors.push({
        field: 'identifier',
        message: 'Patient must have at least one identifier',
        severity: 'error'
      });
    } else {
      const abhaIdentifier = patient.identifier.find(
        id => id.system === 'https://healthid.ndhm.gov.in'
      );

      if (!abhaIdentifier) {
        errors.push({
          field: 'identifier',
          message: 'Patient must have ABHA ID identifier',
          severity: 'error'
        });
      } else if (!validateABHAId(abhaIdentifier.value)) {
        errors.push({
          field: 'identifier.value',
          message: 'ABHA ID must be 14 digits',
          severity: 'error'
        });
      }
    }

    // Validate name
    if (!patient.name || patient.name.length === 0) {
      errors.push({
        field: 'name',
        message: 'Patient must have at least one name',
        severity: 'error'
      });
    }

    // Validate gender
    if (!patient.gender) {
      errors.push({
        field: 'gender',
        message: 'Patient gender is required',
        severity: 'error'
      });
    } else if (!['male', 'female', 'other', 'unknown'].includes(patient.gender)) {
      errors.push({
        field: 'gender',
        message: 'Invalid gender value',
        severity: 'error'
      });
    }

    // Validate birthDate format
    if (patient.birthDate && !/^\d{4}-\d{2}-\d{2}$/.test(patient.birthDate)) {
      errors.push({
        field: 'birthDate',
        message: 'Birth date must be in YYYY-MM-DD format',
        severity: 'error'
      });
    }

    return {
      valid: errors.filter(e => e.severity === 'error').length === 0,
      errors
    };
  }

  /**
   * Validate Medical DocumentReference
   */
  validateDocumentReference(docRef: MedicalDocumentReference): ValidationResult {
    const errors: ValidationError[] = [];

    // Check resource type
    if (docRef.resourceType !== 'DocumentReference') {
      errors.push({
        field: 'resourceType',
        message: 'Resource type must be "DocumentReference"',
        severity: 'error'
      });
    }

    // Check status
    if (docRef.status !== 'current') {
      errors.push({
        field: 'status',
        message: 'DocumentReference status must be "current"',
        severity: 'error'
      });
    }

    // Validate type coding
    if (!docRef.type?.coding || docRef.type.coding.length === 0) {
      errors.push({
        field: 'type.coding',
        message: 'DocumentReference must have type coding',
        severity: 'error'
      });
    } else {
      const loinc = docRef.type.coding.find(c => c.system === 'http://loinc.org');
      if (!loinc) {
        errors.push({
          field: 'type.coding',
          message: 'DocumentReference must have LOINC code',
          severity: 'error'
        });
      }
    }

    // Validate subject reference
    if (!docRef.subject?.reference) {
      errors.push({
        field: 'subject.reference',
        message: 'DocumentReference must reference a Patient',
        severity: 'error'
      });
    } else if (!docRef.subject.reference.startsWith('Patient/')) {
      errors.push({
        field: 'subject.reference',
        message: 'Subject reference must be to a Patient resource',
        severity: 'error'
      });
    }

    // Validate content
    if (!docRef.content || docRef.content.length === 0) {
      errors.push({
        field: 'content',
        message: 'DocumentReference must have at least one content attachment',
        severity: 'error'
      });
    } else {
      const attachment = docRef.content[0].attachment;

      if (!attachment.url) {
        errors.push({
          field: 'content[0].attachment.url',
          message: 'Attachment must have a URL',
          severity: 'error'
        });
      }

      if (!attachment.contentType) {
        errors.push({
          field: 'content[0].attachment.contentType',
          message: 'Attachment must have a content type',
          severity: 'error'
        });
      } else if (!isValidContentType(attachment.contentType)) {
        errors.push({
          field: 'content[0].attachment.contentType',
          message: 'Invalid content type. Must be image/jpeg, image/png, or application/pdf',
          severity: 'error'
        });
      }
    }

    return {
      valid: errors.filter(e => e.severity === 'error').length === 0,
      errors
    };
  }

  /**
   * Validate Extracted Condition
   */
  validateCondition(condition: ExtractedCondition): ValidationResult {
    const errors: ValidationError[] = [];

    // Check resource type
    if (condition.resourceType !== 'Condition') {
      errors.push({
        field: 'resourceType',
        message: 'Resource type must be "Condition"',
        severity: 'error'
      });
    }

    // Validate code
    if (!condition.code?.coding || condition.code.coding.length === 0) {
      errors.push({
        field: 'code.coding',
        message: 'Condition must have at least one code',
        severity: 'error'
      });
    } else {
      // Validate ICD-10 code
      const icd10 = condition.code.coding.find(c => c.system === 'http://hl7.org/fhir/sid/icd-10');
      if (icd10) {
        if (!validateICD10Code(icd10.code)) {
          errors.push({
            field: 'code.coding[ICD-10].code',
            message: 'Invalid ICD-10 code format',
            severity: 'error'
          });
        }
      }

      // Validate SNOMED code
      const snomed = condition.code.coding.find(c => c.system === 'http://snomed.info/sct');
      if (snomed) {
        if (!validateSNOMEDCode(snomed.code)) {
          errors.push({
            field: 'code.coding[SNOMED].code',
            message: 'Invalid SNOMED CT code format',
            severity: 'error'
          });
        }
      }
    }

    // Validate subject reference
    if (!condition.subject?.reference) {
      errors.push({
        field: 'subject.reference',
        message: 'Condition must reference a Patient',
        severity: 'error'
      });
    } else if (!condition.subject.reference.startsWith('Patient/')) {
      errors.push({
        field: 'subject.reference',
        message: 'Subject reference must be to a Patient resource',
        severity: 'error'
      });
    }

    // Validate extraction confidence extension
    if (condition.extension) {
      const confidenceExt = condition.extension.find(e => e.url === 'extraction-confidence');
      if (confidenceExt && confidenceExt.valueDecimal !== undefined) {
        if (!validateConfidence(confidenceExt.valueDecimal)) {
          errors.push({
            field: 'extension[extraction-confidence].valueDecimal',
            message: 'Confidence must be between 0.0 and 1.0',
            severity: 'error'
          });
        }
      }
    }

    // Validate clinical status
    if (condition.clinicalStatus) {
      const validStatuses = ['active', 'recurrence', 'relapse', 'inactive', 'remission', 'resolved'];
      const status = condition.clinicalStatus.coding?.[0]?.code;
      if (status && !validStatuses.includes(status)) {
        errors.push({
          field: 'clinicalStatus.coding[0].code',
          message: 'Invalid clinical status',
          severity: 'error'
        });
      }
    }

    return {
      valid: errors.filter(e => e.severity === 'error').length === 0,
      errors
    };
  }

  /**
   * Validate any FHIR resource
   */
  validate(resource: Resource): ValidationResult {
    switch (resource.resourceType) {
      case 'Patient':
        return this.validatePatient(resource as ABDMPatient);
      case 'DocumentReference':
        return this.validateDocumentReference(resource as MedicalDocumentReference);
      case 'Condition':
        return this.validateCondition(resource as ExtractedCondition);
      default:
        return {
          valid: false,
          errors: [
            {
              field: 'resourceType',
              message: `Unsupported resource type: ${resource.resourceType}`,
              severity: 'error'
            }
          ]
        };
    }
  }
}
