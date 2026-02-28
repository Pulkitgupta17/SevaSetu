# Design Document: SevaSetu Healthcare AI

## Overview

SevaSetu is a production-grade healthcare AI system designed to transform physical medical records into actionable insurance benefits and empathetic patient education for rural India. The system employs a Multi-Agent Orchestration architecture using the Model Context Protocol (MCP) to coordinate three specialized agents that handle document processing, benefit mapping, and multilingual patient communication.

The architecture leverages AWS serverless services to ensure scalability, HIPAA-level security, and offline-first capabilities essential for rural healthcare delivery. The system integrates with India's Ayushman Bharat Digital Mission (ABDM) infrastructure through FHIR-compliant data exchange.

## Architecture

### High-Level Architecture

The system follows a serverless, event-driven architecture on AWS with three main layers:

1. **Ingestion Layer**: Handles document upload, preprocessing, and initial validation
2. **Processing Layer**: Multi-agent orchestration for document analysis, benefit mapping, and translation
3. **Delivery Layer**: ASHA worker dashboard and voice-first patient interface

### AWS Services Stack

- **Compute**: AWS Lambda for serverless processing, Amazon ECS for MCP server hosting
- **Storage**: Amazon S3 for document storage, AWS HealthLake for FHIR data
- **AI/ML**: Amazon Bedrock for agent orchestration, Amazon Textract for OCR, Amazon Comprehend Medical for entity extraction, Amazon Polly for voice synthesis
- **Data**: Amazon OpenSearch for benefit registry search, Amazon DynamoDB for session management
- **Security**: AWS KMS for encryption, Amazon Cognito for authentication, AWS WAF for protection
- **Integration**: Amazon API Gateway for REST APIs, Amazon EventBridge for event routing

### Multi-Agent Orchestration

The system uses Amazon Bedrock Agents with MCP servers to coordinate three specialized agents:

1. **Lipi-Scan Scribe (Agent A)**: Vision and structured extraction
2. **Scheme Sarthi (Agent B)**: RAG-based benefit mapping
3. **Sanskriti Liaison (Agent C)**: Empathetic multilingual translation

## Components and Interfaces

### 1. Document Ingestion Service

**Purpose**: Secure upload and preprocessing of medical documents

**Components**:
- S3 bucket with server-side encryption (KMS)
- Lambda function for document validation and metadata extraction
- EventBridge rule to trigger processing pipeline

**Interfaces**:
```typescript
interface DocumentUpload {
  documentId: string;
  patientId: string;
  documentType: 'prescription' | 'discharge_summary' | 'lab_report';
  uploadedBy: string; // ASHA worker ID
  timestamp: Date;
  s3Location: string;
}

interface DocumentValidation {
  isValid: boolean;
  documentFormat: string;
  estimatedPages: number;
  qualityScore: number; // 0-100
  errors?: string[];
}
```

### 2. Lipi-Scan Scribe MCP Server

**Purpose**: OCR and clinical entity extraction from handwritten medical documents

**MCP Server Specification**:
- **Server Name**: `lipi-scan-server`
- **Port**: 8000
- **Protocol**: HTTP with MCP RPC
- **Container**: ARM64 compatible

**Tools Provided**:
```typescript
interface LipiScanTools {
  extractText(documentId: string): Promise<ExtractedText>;
  identifyEntities(text: string): Promise<ClinicalEntities>;
  validateExtraction(entities: ClinicalEntities): Promise<ValidationResult>;
}

interface ExtractedText {
  documentId: string;
  rawText: string;
  confidence: number;
  regions: TextRegion[];
}

interface ClinicalEntities {
  medications: Medication[];
  diagnoses: Diagnosis[];
  procedures: Procedure[];
  dosages: Dosage[];
  instructions: Instruction[];
}

interface Medication {
  name: string;
  genericName?: string;
  confidence: number;
  icd10Code?: string;
  snomedCode?: string;
}
```

**Implementation**:
- Amazon Textract for OCR with 86% accuracy on handwritten text
- Amazon Comprehend Medical for clinical entity extraction
- Custom ML model for Indian medical terminology recognition
- Validation layer for extracted entities

### 3. Scheme Sarthi MCP Server

**Purpose**: RAG-based benefit mapping against PM-JAY registry

**MCP Server Specification**:
- **Server Name**: `sarthi-registry-server`
- **Port**: 8000
- **Protocol**: HTTP with MCP RPC
- **Container**: ARM64 compatible

**Tools Provided**:
```typescript
interface SarthiTools {
  searchBenefits(codes: MedicalCodes): Promise<BenefitMatches>;
  validateEligibility(patientId: string, benefits: BenefitMatches): Promise<EligibilityResult>;
  getSimilarProcedures(procedure: string): Promise<AlternativeProcedures>;
}

interface MedicalCodes {
  icd10Codes: string[];
  snomedCodes: string[];
  procedureCodes: string[];
}

interface BenefitMatches {
  directMatches: Benefit[];
  relatedBenefits: Benefit[];
  totalCoverage: number;
  eligibilityRequirements: string[];
}

interface Benefit {
  procedureCode: string;
  procedureName: string;
  packageRate: number;
  preAuthRequired: boolean;
  eligibilityCriteria: string[];
  hospitalTier: 'primary' | 'secondary' | 'tertiary';
}
```

**Implementation**:
- Amazon OpenSearch with PM-JAY benefit registry data
- Amazon Bedrock Knowledge Base for semantic search
- Vector embeddings for procedure similarity matching
- Real-time sync with NHA registry updates

### 4. Sanskriti Liaison MCP Server

**Purpose**: Empathetic multilingual translation with cultural context

**MCP Server Specification**:
- **Server Name**: `bhasha-bridge-server`
- **Port**: 8000
- **Protocol**: HTTP with MCP RPC
- **Container**: ARM64 compatible

**Tools Provided**:
```typescript
interface SanskritiTools {
  translateMedical(content: MedicalContent, targetLanguage: string): Promise<TranslatedContent>;
  generateAnalogies(concept: string, culture: CulturalContext): Promise<Analogy[]>;
  synthesizeVoice(text: string, language: string, voice: VoiceProfile): Promise<AudioContent>;
}

interface MedicalContent {
  diagnosis: string;
  treatment: string;
  instructions: string[];
  benefits: BenefitMatches;
}

interface TranslatedContent {
  translatedText: string;
  culturalAnalogies: Analogy[];
  simplificationLevel: 'basic' | 'intermediate' | 'advanced';
  confidence: number;
}

interface Analogy {
  concept: string;
  analogy: string;
  culturalContext: string;
  effectiveness: number;
}
```

**Implementation**:
- Amazon Bedrock with Claude for contextual translation
- Custom prompt engineering for rural analogies
- Amazon Polly with Kajal voice for Hindi and Indian English
- Cultural context database for regional customization

### 5. ASHA Worker Dashboard

**Purpose**: Mobile-optimized interface for community health workers

**Components**:
- React Progressive Web App (PWA)
- Amazon Cognito for authentication
- Amazon API Gateway for backend communication
- Service Worker for offline functionality

**Key Features**:
- Patient case management
- Document upload and processing status
- Benefit eligibility overview
- Voice explanation generation
- Offline data synchronization

**Interface**:
```typescript
interface ASHADashboard {
  patients: PatientCase[];
  uploadDocument(file: File, patientId: string): Promise<UploadResult>;
  getProcessingStatus(documentId: string): Promise<ProcessingStatus>;
  generateVoiceExplanation(patientId: string, language: string): Promise<AudioContent>;
  syncOfflineData(): Promise<SyncResult>;
}

interface PatientCase {
  patientId: string;
  name: string;
  documents: ProcessedDocument[];
  eligibleBenefits: Benefit[];
  lastUpdated: Date;
  status: 'processing' | 'completed' | 'requires_attention';
}
```

### 6. Voice-First Patient Interface

**Purpose**: Audio-based interaction for patients with limited literacy

**Components**:
- Amazon Lex for voice interaction
- Amazon Polly for speech synthesis
- WebRTC for real-time audio streaming
- Progressive Web App for mobile access

**Conversation Flow**:
1. Patient identification (voice or ABHA ID)
2. Document status inquiry
3. Benefit explanation in preferred language
4. Next steps guidance

## Data Models

### FHIR Resource Models

The system uses ABDM-compliant FHIR R4 resources:

```typescript
// Patient Resource (ABDM Profile)
interface ABDMPatient extends fhir4.Patient {
  identifier: [
    {
      use: 'official';
      system: 'https://healthid.ndhm.gov.in';
      value: string; // ABHA ID
    }
  ];
  extension: [
    {
      url: 'https://nrces.in/ndhm/fhir/r4/StructureDefinition/patient-religion';
      valueCodeableConcept: fhir4.CodeableConcept;
    }
  ];
}

// DocumentReference for uploaded medical documents
interface MedicalDocumentReference extends fhir4.DocumentReference {
  status: 'current';
  type: {
    coding: [
      {
        system: 'http://loinc.org';
        code: '11506-3' | '18842-5' | '11488-4'; // Prescription | Discharge | Lab
      }
    ];
  };
  content: [
    {
      attachment: {
        contentType: 'image/jpeg' | 'image/png' | 'application/pdf';
        url: string; // S3 URL
      };
    }
  ];
}

// Condition Resource for extracted diagnoses
interface ExtractedCondition extends fhir4.Condition {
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
  };
  extension: [
    {
      url: 'extraction-confidence';
      valueDecimal: number; // 0.0 - 1.0
    }
  ];
}
```

### Benefit Registry Data Model

```typescript
interface PMJAYBenefit {
  packageCode: string;
  packageName: string;
  procedureCode: string;
  procedureName: string;
  packageRate: number;
  preAuthRequired: boolean;
  followUpDays: number;
  implantData: {
    implantCode?: string;
    implantRate?: number;
  };
  restrictions: {
    ageLimit?: { min: number; max: number };
    genderSpecific?: 'male' | 'female';
    specialConditions?: string[];
  };
  hospitalTier: 'primary' | 'secondary' | 'tertiary';
  specialty: string;
  icd10Mapping: string[];
  snomedMapping: string[];
}
```

### Session and Processing State

```typescript
interface ProcessingSession {
  sessionId: string;
  patientId: string;
  ashaWorkerId: string;
  documents: DocumentProcessingState[];
  currentStep: 'upload' | 'extraction' | 'mapping' | 'translation' | 'complete';
  createdAt: Date;
  updatedAt: Date;
  offlineMode: boolean;
}

interface DocumentProcessingState {
  documentId: string;
  status: 'uploaded' | 'extracting' | 'mapping' | 'translating' | 'complete' | 'error';
  extractedEntities?: ClinicalEntities;
  mappedBenefits?: BenefitMatches;
  translations?: { [language: string]: TranslatedContent };
  errors?: ProcessingError[];
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

The following properties define the correctness requirements for SevaSetu and will be validated through property-based testing:

### Property 1: OCR Accuracy Threshold
*For any* handwritten medical document in supported formats, OCR extraction should achieve at least 95% accuracy when compared to ground truth text.
**Validates: Requirements 1.1**

### Property 2: Clinical Entity Extraction Completeness
*For any* medical text containing clinical information, entity extraction should identify and structure all present medications, diagnoses, and procedures with appropriate confidence scores.
**Validates: Requirements 1.2**

### Property 3: Medical Code Mapping Consistency
*For any* extracted clinical entity that has a known ICD-10 or SNOMED mapping, the system should return valid, standardized codes.
**Validates: Requirements 1.3**

### Property 4: Document Format Support
*For any* document in supported formats (prescriptions, discharge summaries, lab reports), the system should successfully process and extract relevant information.
**Validates: Requirements 1.5**

### Property 5: Benefit Registry Query Completeness
*For any* valid ICD-10 or SNOMED code, querying the PM-JAY registry should return all applicable benefits with complete coverage details including costs and eligibility criteria.
**Validates: Requirements 2.1, 2.2**

### Property 6: Benefit Fallback Suggestions
*For any* medical code with no direct benefit matches, the system should provide related covered procedures or treatments as alternatives.
**Validates: Requirements 2.3**

### Property 7: Verified Data Source Integrity
*For any* benefit information returned by the system, all data should reference verified NHA registry sources with no fabricated or hallucinated content.
**Validates: Requirements 2.4, 9.3**

### Property 8: Multilingual Translation Coverage
*For any* medical content requiring translation, the system should produce accurate translations in all supported regional languages (Hindi, Tamil, Marathi) with appropriate rural analogies.
**Validates: Requirements 3.1, 3.2, 6.2**

### Property 9: Voice Synthesis Quality
*For any* patient education content, the system should generate clear, empathetic audio output using neural Indian accents in the patient's preferred language.
**Validates: Requirements 3.3, 3.5**

### Property 10: FHIR Compliance and Validation
*For any* medical data processed by the system, the output should conform to ABDM FHIR profiles with valid resource relationships and pass schema validation.
**Validates: Requirements 4.1, 4.2, 4.3, 4.4**

### Property 11: Dashboard Information Completeness
*For any* patient case displayed in the ASHA dashboard, all required information (processing status, benefit eligibility, next steps) should be present and accessible.
**Validates: Requirements 5.2**

### Property 12: Dashboard Functionality
*For any* set of patient records, the dashboard should provide working search, filter, and sorting capabilities that return accurate results.
**Validates: Requirements 5.3**

### Property 13: Voice Interface Language Support
*For any* supported Indian language or dialect, the voice interface should accept input and provide appropriate responses.
**Validates: Requirements 6.4**

### Property 14: Data Encryption Compliance
*For any* PHI data handled by the system, encryption should be applied using industry-standard algorithms both in transit and at rest.
**Validates: Requirements 7.1**

### Property 15: Access Control and Audit Logging
*For any* medical document processing operation, appropriate access controls should be enforced and audit logs should be created with complete operation details.
**Validates: Requirements 7.2**

### Property 16: Data Anonymization Effectiveness
*For any* patient data processed for analytics, anonymization should remove all personally identifiable information while preserving clinical utility.
**Validates: Requirements 7.4**

### Property 17: Offline Processing Continuity
*For any* document processing operation, the system should continue functioning using local capabilities when network connectivity is unavailable.
**Validates: Requirements 8.1**

### Property 18: Automatic Data Synchronization
*For any* offline processing session, data should automatically synchronize with cloud services when connectivity is restored, with critical data prioritized during bandwidth limitations.
**Validates: Requirements 8.2, 8.4**

### Property 19: AI Safety Boundaries
*For any* medical document processing, the system should only interpret existing information without generating independent medical diagnoses or unauthorized medical advice.
**Validates: Requirements 9.1, 9.4**

### Property 20: Educational Content Disclaimers
*For any* patient education content generated, appropriate disclaimers should be included indicating the content is educational and not medical advice.
**Validates: Requirements 9.2**

### Property 21: Performance Response Times
*For any* system operation, response times should meet specified requirements: OCR within 30 seconds, benefit queries within 5 seconds, and translations within 10 seconds.
**Validates: Requirements 10.1, 10.2, 10.3**

### Property 22: System Scalability
*For any* increase in system load, the architecture should automatically scale resources to maintain performance and support at least 1000 concurrent document processing operations per hour.
**Validates: Requirements 10.4, 10.5**

### Property 23: Error Handling and User Guidance
*For any* system error or failure condition, clear, actionable error messages should be provided with appropriate guidance for resolution or manual correction.
**Validates: Requirements 1.4, 4.5, 6.3, 8.5**

## Error Handling

### Error Classification

The system implements a comprehensive error handling strategy with four error categories:

1. **Input Validation Errors**: Invalid document formats, corrupted files, missing required fields
2. **Processing Errors**: OCR failures, entity extraction errors, translation failures
3. **Integration Errors**: FHIR validation failures, registry query timeouts, voice synthesis errors
4. **System Errors**: Network connectivity issues, service unavailability, resource constraints

### Error Response Strategy

```typescript
interface ErrorResponse {
  errorId: string;
  category: 'validation' | 'processing' | 'integration' | 'system';
  severity: 'low' | 'medium' | 'high' | 'critical';
  message: string;
  userMessage: string; // Simplified for ASHA workers
  suggestedActions: string[];
  retryable: boolean;
  timestamp: Date;
}
```

### Graceful Degradation

- **OCR Failures**: Fall back to manual text entry with guided templates
- **Benefit Mapping Failures**: Provide general PM-JAY information and suggest manual verification
- **Translation Failures**: Fall back to English with simplified medical terminology
- **Voice Synthesis Failures**: Provide text-based explanations with visual aids
- **Offline Mode**: Cache essential data and queue operations for later synchronization

### Circuit Breaker Pattern

Implement circuit breakers for external service calls:
- **PM-JAY Registry**: 5 failures in 60 seconds triggers 5-minute circuit break
- **FHIR Validation**: 3 failures in 30 seconds triggers 2-minute circuit break
- **Voice Synthesis**: 10 failures in 120 seconds triggers 10-minute circuit break

## Testing Strategy

### Dual Testing Approach

The system requires both unit testing and property-based testing to ensure comprehensive coverage:

**Unit Tests**: Verify specific examples, edge cases, and error conditions
- Integration points between MCP servers
- FHIR resource validation with known good/bad examples
- Specific medical terminology extraction cases
- Error handling scenarios with known inputs

**Property Tests**: Verify universal properties across all inputs
- OCR accuracy across diverse handwritten samples
- Entity extraction completeness for medical text variations
- Benefit mapping consistency for all valid medical codes
- Translation quality across supported languages
- Performance requirements under various load conditions

### Property-Based Testing Configuration

- **Testing Framework**: Use Hypothesis for Python-based MCP servers, fast-check for TypeScript components
- **Test Iterations**: Minimum 100 iterations per property test to ensure statistical significance
- **Test Data Generation**: 
  - Medical document images with varying handwriting styles and quality
  - Clinical text with diverse medical terminology and formats
  - ICD-10/SNOMED code combinations from official registries
  - Patient data with various demographic and clinical profiles

### Test Tag Format

Each property test must reference its design document property:
**Feature: sevasetu-healthcare-ai, Property {number}: {property_text}**

Example:
```python
@given(medical_document=medical_document_strategy())
def test_ocr_accuracy_threshold(medical_document):
    """Feature: sevasetu-healthcare-ai, Property 1: OCR Accuracy Threshold"""
    result = lipi_scan_scribe.extract_text(medical_document)
    assert result.confidence >= 0.95
```

### Integration Testing

- **End-to-End Workflows**: Test complete patient journey from document upload to voice explanation
- **MCP Server Communication**: Verify proper message passing between agents
- **FHIR Compliance**: Validate against ABDM test servers
- **Offline Synchronization**: Test data consistency after network interruptions
- **Performance Under Load**: Simulate concurrent ASHA worker usage patterns

### Security Testing

- **Penetration Testing**: Regular security assessments of API endpoints
- **Data Privacy Audits**: Verify PHI handling compliance
- **Access Control Validation**: Test role-based permissions
- **Encryption Verification**: Validate data protection in transit and at rest