# SevaSetu FHIR Models

ABDM-compliant FHIR R4 resource models for the SevaSetu healthcare AI system.

## Overview

This package provides TypeScript models and validators for FHIR resources that conform to India's Ayushman Bharat Digital Mission (ABDM) specifications.

## Features

- **ABDM Patient**: Patient resource with ABHA ID support
- **Medical DocumentReference**: References to uploaded medical documents
- **Extracted Condition**: Condition resources with ICD-10 and SNOMED codes
- **FHIR Validator**: Comprehensive validation against ABDM specifications

## Installation

```bash
npm install @sevasetu/fhir-models
```

## Usage

### Creating an ABDM Patient

```typescript
import { createABDMPatient } from '@sevasetu/fhir-models';

const patient = createABDMPatient({
  abhaId: '12345678901234',
  name: {
    given: ['Rajesh'],
    family: 'Kumar'
  },
  gender: 'male',
  birthDate: '1985-06-15',
  phone: '+919876543210',
  address: {
    line: ['123 Main Street'],
    city: 'Mumbai',
    state: 'Maharashtra',
    postalCode: '400001',
    country: 'India'
  }
});
```

### Creating a Medical DocumentReference

```typescript
import { createMedicalDocumentReference } from '@sevasetu/fhir-models';

const docRef = createMedicalDocumentReference({
  documentType: 'prescription',
  patientReference: 'Patient/123',
  s3Url: 'https://s3.amazonaws.com/bucket/prescription.pdf',
  contentType: 'application/pdf',
  uploadedBy: 'ASHA001',
  documentDate: '2024-03-01T10:30:00Z'
});
```

### Creating an Extracted Condition

```typescript
import { createExtractedCondition } from '@sevasetu/fhir-models';

const condition = createExtractedCondition({
  patientReference: 'Patient/123',
  icd10Code: 'E11.9',
  icd10Display: 'Type 2 diabetes mellitus without complications',
  snomedCode: '44054006',
  snomedDisplay: 'Diabetes mellitus type 2',
  confidence: 0.95,
  clinicalStatus: 'active',
  verificationStatus: 'confirmed'
});
```

### Validating FHIR Resources

```typescript
import { FHIRValidator } from '@sevasetu/fhir-models';

const validator = new FHIRValidator();

// Validate a patient
const result = validator.validatePatient(patient);

if (!result.valid) {
  console.error('Validation errors:', result.errors);
}

// Validate any resource
const genericResult = validator.validate(patient);
```

## FHIR Resource Models

### ABDMPatient

Extends FHIR R4 Patient with ABDM-specific requirements:
- ABHA ID (14-digit identifier)
- ABDM Patient profile conformance
- Religion extension support
- Indian address format

### MedicalDocumentReference

Supports three document types:
- **Prescription** (LOINC: 11506-3)
- **Discharge Summary** (LOINC: 18842-5)
- **Lab Report** (LOINC: 11488-4)

Features:
- S3 URL storage
- Content type validation (JPEG, PNG, PDF)
- File hash and size tracking
- ASHA worker attribution

### ExtractedCondition

Condition resource with:
- ICD-10 and SNOMED CT codes
- Extraction confidence score (0.0-1.0)
- Clinical and verification status
- Patient reference

## Validation

The `FHIRValidator` class provides comprehensive validation:

### Patient Validation
- ABHA ID format (14 digits)
- Required fields (name, gender)
- Birth date format (YYYY-MM-DD)
- ABDM profile conformance

### DocumentReference Validation
- Status must be "current"
- LOINC code required
- Patient reference required
- Valid content type
- S3 URL present

### Condition Validation
- Valid ICD-10 code format
- Valid SNOMED CT code format
- Confidence between 0.0 and 1.0
- Patient reference required
- Valid clinical status

## Testing

```bash
# Run tests
npm test

# Run tests with coverage
npm test -- --coverage

# Run tests in watch mode
npm test -- --watch
```

## Requirements Coverage

- ✅ Requirement 4.1: ABDM FHIR profile conformance
- ✅ Requirement 4.2: FHIR resource relationships
- ✅ Requirement 4.3: Standard FHIR APIs
- ✅ Requirement 4.4: ABDM specification validation
- ✅ Requirement 4.5: Detailed error reporting

## API Reference

### Functions

- `createABDMPatient(params)`: Create ABDM Patient resource
- `createMedicalDocumentReference(params)`: Create DocumentReference
- `createExtractedCondition(params)`: Create Condition resource
- `validateABHAId(abhaId)`: Validate ABHA ID format
- `validateICD10Code(code)`: Validate ICD-10 code format
- `validateSNOMEDCode(code)`: Validate SNOMED CT code format
- `validateConfidence(confidence)`: Validate confidence score
- `isValidContentType(contentType)`: Validate document content type

### Classes

- `FHIRValidator`: Main validator class
  - `validatePatient(patient)`: Validate Patient resource
  - `validateDocumentReference(docRef)`: Validate DocumentReference
  - `validateCondition(condition)`: Validate Condition resource
  - `validate(resource)`: Validate any supported resource

## License

MIT

## Contributing

Contributions are welcome! Please ensure all tests pass and add tests for new features.
