/**
 * Unit tests for FHIR Validator
 */

import { FHIRValidator } from '../validator/FHIRValidator';
import { createABDMPatient } from '../models/ABDMPatient';
import { createMedicalDocumentReference } from '../models/MedicalDocumentReference';
import { createExtractedCondition } from '../models/ExtractedCondition';

describe('FHIRValidator', () => {
  let validator: FHIRValidator;

  beforeEach(() => {
    validator = new FHIRValidator();
  });

  describe('validatePatient', () => {
    it('should validate a valid ABDM Patient', () => {
      const patient = createABDMPatient({
        abhaId: '12345678901234',
        name: {
          given: ['Rajesh'],
          family: 'Kumar'
        },
        gender: 'male',
        birthDate: '1985-06-15'
      });

      const result = validator.validatePatient(patient);

      expect(result.valid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });

    it('should reject patient with invalid ABHA ID', () => {
      const patient = createABDMPatient({
        abhaId: '123', // Too short
        name: {
          given: ['Rajesh'],
          family: 'Kumar'
        },
        gender: 'male',
        birthDate: '1985-06-15'
      });

      const result = validator.validatePatient(patient);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'identifier.value',
          message: 'ABHA ID must be 14 digits'
        })
      );
    });

    it('should reject patient without name', () => {
      const patient = createABDMPatient({
        abhaId: '12345678901234',
        name: {
          given: ['Rajesh'],
          family: 'Kumar'
        },
        gender: 'male',
        birthDate: '1985-06-15'
      });

      patient.name = [];

      const result = validator.validatePatient(patient);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'name',
          message: 'Patient must have at least one name'
        })
      );
    });

    it('should reject patient with invalid gender', () => {
      const patient = createABDMPatient({
        abhaId: '12345678901234',
        name: {
          given: ['Rajesh'],
          family: 'Kumar'
        },
        gender: 'male',
        birthDate: '1985-06-15'
      });

      (patient as any).gender = 'invalid';

      const result = validator.validatePatient(patient);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'gender',
          message: 'Invalid gender value'
        })
      );
    });

    it('should reject patient with invalid birthDate format', () => {
      const patient = createABDMPatient({
        abhaId: '12345678901234',
        name: {
          given: ['Rajesh'],
          family: 'Kumar'
        },
        gender: 'male',
        birthDate: '15/06/1985' // Wrong format
      });

      const result = validator.validatePatient(patient);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'birthDate',
          message: 'Birth date must be in YYYY-MM-DD format'
        })
      );
    });
  });

  describe('validateDocumentReference', () => {
    it('should validate a valid DocumentReference', () => {
      const docRef = createMedicalDocumentReference({
        documentType: 'prescription',
        patientReference: 'Patient/123',
        s3Url: 'https://s3.amazonaws.com/bucket/doc.pdf',
        contentType: 'application/pdf'
      });

      const result = validator.validateDocumentReference(docRef);

      expect(result.valid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });

    it('should reject DocumentReference with invalid status', () => {
      const docRef = createMedicalDocumentReference({
        documentType: 'prescription',
        patientReference: 'Patient/123',
        s3Url: 'https://s3.amazonaws.com/bucket/doc.pdf',
        contentType: 'application/pdf'
      });

      (docRef as any).status = 'superseded';

      const result = validator.validateDocumentReference(docRef);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'status',
          message: 'DocumentReference status must be "current"'
        })
      );
    });

    it('should reject DocumentReference without subject', () => {
      const docRef = createMedicalDocumentReference({
        documentType: 'prescription',
        patientReference: 'Patient/123',
        s3Url: 'https://s3.amazonaws.com/bucket/doc.pdf',
        contentType: 'application/pdf'
      });

      delete docRef.subject;

      const result = validator.validateDocumentReference(docRef);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'subject.reference',
          message: 'DocumentReference must reference a Patient'
        })
      );
    });

    it('should reject DocumentReference with invalid content type', () => {
      const docRef = createMedicalDocumentReference({
        documentType: 'prescription',
        patientReference: 'Patient/123',
        s3Url: 'https://s3.amazonaws.com/bucket/doc.pdf',
        contentType: 'application/pdf'
      });

      docRef.content[0].attachment.contentType = 'text/plain' as any;

      const result = validator.validateDocumentReference(docRef);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'content[0].attachment.contentType',
          message: 'Invalid content type. Must be image/jpeg, image/png, or application/pdf'
        })
      );
    });

    it('should reject DocumentReference without content URL', () => {
      const docRef = createMedicalDocumentReference({
        documentType: 'prescription',
        patientReference: 'Patient/123',
        s3Url: 'https://s3.amazonaws.com/bucket/doc.pdf',
        contentType: 'application/pdf'
      });

      delete docRef.content[0].attachment.url;

      const result = validator.validateDocumentReference(docRef);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'content[0].attachment.url',
          message: 'Attachment must have a URL'
        })
      );
    });
  });

  describe('validateCondition', () => {
    it('should validate a valid Condition', () => {
      const condition = createExtractedCondition({
        patientReference: 'Patient/123',
        icd10Code: 'E11.9',
        icd10Display: 'Type 2 diabetes mellitus without complications',
        snomedCode: '44054006',
        snomedDisplay: 'Diabetes mellitus type 2',
        confidence: 0.95
      });

      const result = validator.validateCondition(condition);

      expect(result.valid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });

    it('should reject Condition with invalid ICD-10 code', () => {
      const condition = createExtractedCondition({
        patientReference: 'Patient/123',
        icd10Code: 'INVALID',
        icd10Display: 'Invalid code',
        snomedCode: '44054006',
        snomedDisplay: 'Diabetes mellitus type 2',
        confidence: 0.95
      });

      const result = validator.validateCondition(condition);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'code.coding[ICD-10].code',
          message: 'Invalid ICD-10 code format'
        })
      );
    });

    it('should reject Condition with invalid SNOMED code', () => {
      const condition = createExtractedCondition({
        patientReference: 'Patient/123',
        icd10Code: 'E11.9',
        icd10Display: 'Type 2 diabetes mellitus',
        snomedCode: 'ABC',
        snomedDisplay: 'Invalid code',
        confidence: 0.95
      });

      const result = validator.validateCondition(condition);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'code.coding[SNOMED].code',
          message: 'Invalid SNOMED CT code format'
        })
      );
    });

    it('should reject Condition with invalid confidence', () => {
      const condition = createExtractedCondition({
        patientReference: 'Patient/123',
        icd10Code: 'E11.9',
        icd10Display: 'Type 2 diabetes mellitus',
        snomedCode: '44054006',
        snomedDisplay: 'Diabetes mellitus type 2',
        confidence: 1.5 // Invalid
      });

      const result = validator.validateCondition(condition);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'extension[extraction-confidence].valueDecimal',
          message: 'Confidence must be between 0.0 and 1.0'
        })
      );
    });

    it('should reject Condition without subject', () => {
      const condition = createExtractedCondition({
        patientReference: 'Patient/123',
        icd10Code: 'E11.9',
        icd10Display: 'Type 2 diabetes mellitus',
        snomedCode: '44054006',
        snomedDisplay: 'Diabetes mellitus type 2',
        confidence: 0.95
      });

      delete condition.subject;

      const result = validator.validateCondition(condition);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'subject.reference',
          message: 'Condition must reference a Patient'
        })
      );
    });
  });

  describe('validate (generic)', () => {
    it('should route to correct validator based on resource type', () => {
      const patient = createABDMPatient({
        abhaId: '12345678901234',
        name: {
          given: ['Rajesh'],
          family: 'Kumar'
        },
        gender: 'male',
        birthDate: '1985-06-15'
      });

      const result = validator.validate(patient);

      expect(result.valid).toBe(true);
    });

    it('should reject unsupported resource types', () => {
      const unsupportedResource = {
        resourceType: 'Observation'
      } as any;

      const result = validator.validate(unsupportedResource);

      expect(result.valid).toBe(false);
      expect(result.errors).toContainEqual(
        expect.objectContaining({
          field: 'resourceType',
          message: 'Unsupported resource type: Observation'
        })
      );
    });
  });
});
