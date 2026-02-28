/**
 * Document types supported by SevaSetu
 */
export type DocumentType = 'prescription' | 'discharge_summary' | 'lab_report';

/**
 * Document upload metadata
 */
export interface DocumentUpload {
  documentId: string;
  patientId: string;
  documentType: DocumentType;
  uploadedBy: string; // ASHA worker ID
  timestamp: Date;
  s3Location: string;
}

/**
 * Document validation result
 */
export interface DocumentValidation {
  isValid: boolean;
  documentFormat: string;
  estimatedPages: number;
  qualityScore: number; // 0-100
  errors?: string[];
}

/**
 * Document metadata extracted from upload
 */
export interface DocumentMetadata {
  fileName: string;
  fileSize: number;
  mimeType: string;
  uploadTimestamp: Date;
  checksum: string;
}

/**
 * EventBridge event payload for document processing
 */
export interface DocumentProcessingEvent {
  eventType: 'document.uploaded';
  documentId: string;
  patientId: string;
  documentType: DocumentType;
  s3Bucket: string;
  s3Key: string;
  uploadedBy: string;
  timestamp: string;
  metadata: DocumentMetadata;
}
