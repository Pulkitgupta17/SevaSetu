/**
 * ABDM-compliant FHIR R4 Patient resource
 * Conforms to NDHM Patient profile
 */

import { Patient, Identifier, Extension, CodeableConcept, HumanName, ContactPoint, Address } from 'fhir/r4';

export interface ABDMPatientIdentifier extends Identifier {
  use: 'official';
  system: 'https://healthid.ndhm.gov.in';
  value: string; // ABHA ID (14 digits)
}

export interface PatientReligionExtension extends Extension {
  url: 'https://nrces.in/ndhm/fhir/r4/StructureDefinition/patient-religion';
  valueCodeableConcept: CodeableConcept;
}

export interface ABDMPatient extends Patient {
  resourceType: 'Patient';
  id?: string;
  meta?: {
    profile: ['https://nrces.in/ndhm/fhir/r4/StructureDefinition/Patient'];
    versionId?: string;
    lastUpdated?: string;
  };
  identifier: ABDMPatientIdentifier[];
  active?: boolean;
  name?: HumanName[];
  telecom?: ContactPoint[];
  gender?: 'male' | 'female' | 'other' | 'unknown';
  birthDate?: string; // YYYY-MM-DD format
  address?: Address[];
  extension?: PatientReligionExtension[];
}

/**
 * Create a new ABDM Patient resource
 */
export function createABDMPatient(params: {
  abhaId: string;
  name: {
    given: string[];
    family: string;
  };
  gender: 'male' | 'female' | 'other' | 'unknown';
  birthDate: string;
  phone?: string;
  address?: {
    line: string[];
    city: string;
    state: string;
    postalCode: string;
    country: string;
  };
  religion?: CodeableConcept;
}): ABDMPatient {
  const patient: ABDMPatient = {
    resourceType: 'Patient',
    meta: {
      profile: ['https://nrces.in/ndhm/fhir/r4/StructureDefinition/Patient']
    },
    identifier: [
      {
        use: 'official',
        system: 'https://healthid.ndhm.gov.in',
        value: params.abhaId
      }
    ],
    active: true,
    name: [
      {
        use: 'official',
        given: params.name.given,
        family: params.name.family
      }
    ],
    gender: params.gender,
    birthDate: params.birthDate
  };

  // Add phone if provided
  if (params.phone) {
    patient.telecom = [
      {
        system: 'phone',
        value: params.phone,
        use: 'mobile'
      }
    ];
  }

  // Add address if provided
  if (params.address) {
    patient.address = [
      {
        use: 'home',
        type: 'physical',
        line: params.address.line,
        city: params.address.city,
        state: params.address.state,
        postalCode: params.address.postalCode,
        country: params.address.country
      }
    ];
  }

  // Add religion extension if provided
  if (params.religion) {
    patient.extension = [
      {
        url: 'https://nrces.in/ndhm/fhir/r4/StructureDefinition/patient-religion',
        valueCodeableConcept: params.religion
      }
    ];
  }

  return patient;
}

/**
 * Validate ABHA ID format (14 digits)
 */
export function validateABHAId(abhaId: string): boolean {
  return /^\d{14}$/.test(abhaId);
}
