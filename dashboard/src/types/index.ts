/**
 * Type definitions for SevaSetu Dashboard
 */

export type DocumentType = 'prescription' | 'discharge_summary' | 'lab_report';
export type ProcessingStatus = 'uploaded' | 'extracting' | 'mapping' | 'translating' | 'complete' | 'error';
export type CaseStatus = 'processing' | 'completed' | 'requires_attention';

export interface Patient {
  id: string;
  abhaId: string;
  name: string;
  age: number;
  gender: 'male' | 'female' | 'other';
  phone?: string;
  village?: string;
  occupation?: string;
  lastVisit?: Date;
}

export interface ProcessedDocument {
  id: string;
  type: DocumentType;
  uploadedAt: Date;
  status: ProcessingStatus;
  s3Url: string;
  extractedEntities?: ClinicalEntities;
  mappedBenefits?: BenefitMatches;
  translations?: Record<string, TranslatedContent>;
  errors?: string[];
}

export interface ClinicalEntities {
  medications: Medication[];
  diagnoses: Diagnosis[];
  procedures: Procedure[];
}

export interface Medication {
  name: string;
  genericName?: string;
  dosage?: string;
  frequency?: string;
  confidence: number;
}

export interface Diagnosis {
  name: string;
  icd10Code?: string;
  snomedCode?: string;
  confidence: number;
}

export interface Procedure {
  name: string;
  procedureCode?: string;
  confidence: number;
}

export interface Benefit {
  packageCode: string;
  packageName: string;
  procedureName: string;
  packageRate: number;
  preAuthRequired: boolean;
  hospitalTier: 'primary' | 'secondary' | 'tertiary';
  specialty: string;
}

export interface BenefitMatches {
  directMatches: Benefit[];
  relatedBenefits: Benefit[];
  totalCoverage: number;
  eligibilityRequirements: string[];
}

export interface TranslatedContent {
  translatedText: string;
  culturalAnalogies: Analogy[];
  simplificationLevel: 'basic' | 'intermediate' | 'advanced';
  confidence: number;
}

export interface Analogy {
  concept: string;
  analogy: string;
  culturalContext: string;
  effectiveness: number;
}

export interface PatientCase {
  patientId: string;
  patient: Patient & { location?: string; conditions?: string[]; occupation?: string };
  documents: ProcessedDocument[];
  benefits: { matched: any[] };
  lastUpdated: Date;
  status: CaseStatus;
  nextSteps?: string[];
}

export interface UploadResult {
  documentId: string;
  success: boolean;
  message: string;
}

export interface AudioContent {
  audioUrl?: string;
  duration: number;
  format: string;
  language: string;
  text: string;
}

export interface SyncStatus {
  lastSync?: Date;
  pendingUploads: number;
  pendingUpdates: number;
  isOnline: boolean;
}

export interface ASHAWorker {
  id: string;
  name: string;
  phone: string;
  village: string;
  district: string;
  state: string;
}
