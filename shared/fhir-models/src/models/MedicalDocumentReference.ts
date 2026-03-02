/**
 * FHIR DocumentReference for uploaded medical documents
 * Supports prescriptions, discharge summaries, and lab reports
 */

import { DocumentReference, Reference, Coding, Attachment } from 'fhir/r4';

export type MedicalDocumentType = 'prescription' | 'discharge_summary' | 'lab_report';

export interface MedicalDocumentReference extends DocumentReference {
  resourceType: 'DocumentReference';
  id?: string;
  meta?: {
    profile: ['https://nrces.in/ndhm/fhir/r4/StructureDefinition/DocumentReference'];
    versionId?: string;
    lastUpdated?: string;
  };
  status: 'current';
  type: {
    coding: [
      {
        system: 'http://loinc.org';
        code: string; // '11506-3' | '18842-5' | '11488-4'
        display: string;
      }
    ];
  };
  subject: Reference; // Reference to Patient
  date?: string; // Document creation date
  author?: Reference[]; // Reference to Practitioner or Organization
  content: [
    {
      attachment: {
        contentType: 'image/jpeg' | 'image/png' | 'application/pdf';
        url: string; // S3 URL
        size?: number;
        hash?: string; // SHA-256 hash
        title?: string;
        creation?: string;
      };
    }
  ];
  context?: {
    encounter?: Reference[];
    period?: {
      start?: string;
      end?: string;
    };
  };
}

/**
 * LOINC codes for medical document types
 */
export const DOCUMENT_TYPE_CODES: Record<MedicalDocumentType, { code: string; display: string }> = {
  prescription: {
    code: '11506-3',
    display: 'Progress note'
  },
  discharge_summary: {
    code: '18842-5',
    display: 'Discharge summary'
  },
  lab_report: {
    code: '11488-4',
    display: 'Consultation note'
  }
};

/**
 * Create a new Medical DocumentReference
 */
export function createMedicalDocumentReference(params: {
  documentType: MedicalDocumentType;
  patientReference: string; // e.g., "Patient/123"
  s3Url: string;
  contentType: 'image/jpeg' | 'image/png' | 'application/pdf';
  uploadedBy?: string; // ASHA worker ID
  documentDate?: string;
  fileSize?: number;
  fileHash?: string;
  title?: string;
}): MedicalDocumentReference {
  const typeCode = DOCUMENT_TYPE_CODES[params.documentType];

  const docRef: MedicalDocumentReference = {
    resourceType: 'DocumentReference',
    meta: {
      profile: ['https://nrces.in/ndhm/fhir/r4/StructureDefinition/DocumentReference']
    },
    status: 'current',
    type: {
      coding: [
        {
          system: 'http://loinc.org',
          code: typeCode.code,
          display: typeCode.display
        }
      ]
    },
    subject: {
      reference: params.patientReference
    },
    content: [
      {
        attachment: {
          contentType: params.contentType,
          url: params.s3Url,
          size: params.fileSize,
          hash: params.fileHash,
          title: params.title || `${params.documentType}_${Date.now()}`,
          creation: params.documentDate || new Date().toISOString()
        }
      }
    ]
  };

  // Add document date
  if (params.documentDate) {
    docRef.date = params.documentDate;
  }

  // Add author (ASHA worker) if provided
  if (params.uploadedBy) {
    docRef.author = [
      {
        reference: `Practitioner/${params.uploadedBy}`,
        display: 'ASHA Worker'
      }
    ];
  }

  return docRef;
}

/**
 * Validate document content type
 */
export function isValidContentType(contentType: string): boolean {
  const validTypes = ['image/jpeg', 'image/png', 'application/pdf'];
  return validTypes.includes(contentType);
}
