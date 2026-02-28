# SevaSetu Healthcare AI - AWS Architecture Diagram

## Visual Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                          SevaSetu Healthcare AI Platform                        │
│                              AWS Cloud Architecture                             │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐    ┌─────────────────┐
│   ASHA Worker   │    │ Rural Patient   │
│   (Mobile App)  │    │  (Voice First)  │
└─────────┬───────┘    └─────────┬───────┘
          │                      │
          ▼                      ▼
┌─────────────────┐    ┌─────────────────┐
│ ASHA Dashboard  │    │ Voice Interface │
│  (React PWA)    │    │ (WebRTC + Lex)  │
│   [EC2/CloudFront] │    │   [EC2/CloudFront] │
└─────────┬───────┘    └─────────┬───────┘
          │                      │
          └──────────┬───────────┘
                     ▼
            ┌─────────────────┐
            │    AWS WAF      │
            │   (Protection)  │
            └─────────┬───────┘
                     ▼
            ┌─────────────────┐
            │  Amazon API     │
            │    Gateway      │
            └─────────┬───────┘
                     ▼
            ┌─────────────────┐
            │ Amazon Cognito  │
            │ (Authentication)│
            └─────────┬───────┘
                     │
┌────────────────────▼────────────────────┐
│          Document Ingestion             │
│  ┌─────────────┐  ┌─────────────────┐   │
│  │ Amazon S3   │  │ AWS Lambda      │   │
│  │ (Encrypted  │◄─┤ (Upload         │   │
│  │ Documents)  │  │  Processor)     │   │
│  └─────────────┘  └─────────┬───────┘   │
│                             │           │
│                   ┌─────────▼───────┐   │
│                   │ Amazon          │   │
│                   │ EventBridge     │   │
│                   └─────────┬───────┘   │
└─────────────────────────────┼───────────┘
                             │
┌────────────────────────────▼────────────────────────────┐
│              Multi-Agent Orchestration                  │
│                                                         │
│  ┌─────────────────────────────────────────────────┐    │
│  │           Amazon Bedrock Agents                 │    │
│  │              (Orchestrator)                     │    │
│  └─────────────────┬───────────────────────────────┘    │
│                    │                                    │
│  ┌─────────────────▼───────────────────────────────┐    │
│  │              MCP Servers (ECS)                  │    │
│  │                                                 │    │
│  │ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ │    │
│  │ │Lipi-Scan    │ │Scheme-Sarthi│ │Sanskriti    │ │    │
│  │ │Scribe       │ │(RAG Benefit │ │Liaison      │ │    │
│  │ │(OCR+Entity  │ │ Mapping)    │ │(Translation │ │    │
│  │ │Extraction)  │ │Port: 8000   │ │ + Voice)    │ │    │
│  │ │Port: 8000   │ │             │ │Port: 8000   │ │    │
│  │ └─────┬───────┘ └─────┬───────┘ └─────┬───────┘ │    │
│  └───────┼───────────────┼───────────────┼─────────┘    │
└──────────┼───────────────┼───────────────┼──────────────┘
           │               │               │
┌──────────▼───────────────▼───────────────▼──────────────┐
│                 AWS AI/ML Services                      │
│                                                         │
│ ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐ │
│ │ Amazon      │ │ Amazon      │ │ Amazon Polly        │ │
│ │ Textract    │ │ Comprehend  │ │ (Voice Synthesis    │ │
│ │ (OCR for    │ │ Medical     │ │ Indian Accents)     │ │
│ │ Handwriting)│ │ (Clinical   │ └─────────────────────┘ │
│ └─────────────┘ │ Entities)   │                         │
│                 └─────────────┘ ┌─────────────────────┐ │
│ ┌─────────────┐                 │ Amazon Lex          │ │
│ │ Amazon      │                 │ (Voice Commands     │ │
│ │ Bedrock     │                 │ & Conversation)     │ │
│ │ (Claude for │                 └─────────────────────┘ │
│ │ Translation)│                                         │
│ └─────────────┘                                         │
└─────────────────────────────────────────────────────────┘
           │               │               │
┌──────────▼───────────────▼───────────────▼──────────────┐
│                 Data Storage Layer                      │
│                                                         │
│ ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐ │
│ │ Amazon      │ │ AWS         │ │ Amazon DynamoDB     │ │
│ │ OpenSearch  │ │ HealthLake  │ │ (Session            │ │
│ │ (PM-JAY     │ │ (FHIR       │ │ Management &        │ │
│ │ Registry    │ │ Resources   │ │ Processing State)   │ │
│ │ Vector DB)  │ │ ABDM Compliant) │ └─────────────────────┘ │
│ └─────────────┘ └─────────────┘                         │
└─────────────────────────────────────────────────────────┘
           │               │
┌──────────▼───────────────▼──────────────┐
│         External Systems                │
│                                         │
│ ┌─────────────┐ ┌─────────────────────┐ │
│ │ NHA PM-JAY  │ │ ABDM FHIR           │ │
│ │ Registry    │ │ Infrastructure      │ │
│ │ (Official   │ │ (National Health    │ │
│ │ Benefits    │ │ Records Exchange)   │ │
│ │ Database)   │ └─────────────────────┘ │
│ └─────────────┘                         │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│              Security & Compliance Layer                │
│                                                         │
│ ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐ │
│ │ AWS KMS     │ │ AWS WAF     │ │ AWS CloudTrail      │ │
│ │ (End-to-End │ │ (DDoS &     │ │ (Audit Logging      │ │
│ │ Encryption) │ │ Attack      │ │ & Compliance        │ │
│ │             │ │ Protection) │ │ Monitoring)         │ │
│ └─────────────┘ └─────────────┘ └─────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

## MCP Server Details

### 1. Lipi-Scan Scribe MCP Server
```
┌─────────────────────────────────────────┐
│        Lipi-Scan Scribe MCP             │
│        (lipi-scan-server)               │
│        Port: 8000                       │
├─────────────────────────────────────────┤
│ Tools:                                  │
│ • extractText(documentId)               │
│ • identifyEntities(text)                │
│ • validateExtraction(entities)          │
├─────────────────────────────────────────┤
│ Integrations:                           │
│ • Amazon Textract (OCR)                 │
│ • Amazon Comprehend Medical             │
│ • Custom Indian Medical Terminology     │
├─────────────────────────────────────────┤
│ Output:                                 │
│ • Clinical Entities (Medications,       │
│   Diagnoses, Procedures)                │
│ • ICD-10 & SNOMED Codes                 │
│ • FHIR Resources                        │
└─────────────────────────────────────────┘
```

### 2. Scheme Sarthi MCP Server
```
┌─────────────────────────────────────────┐
│        Scheme Sarthi MCP                │
│        (sarthi-registry-server)         │
│        Port: 8000                       │
├─────────────────────────────────────────┤
│ Tools:                                  │
│ • searchBenefits(codes)                 │
│ • validateEligibility(patientId)        │
│ • getSimilarProcedures(procedure)       │
├─────────────────────────────────────────┤
│ Integrations:                           │
│ • Amazon OpenSearch (Vector Search)     │
│ • NHA PM-JAY Registry                   │
│ • Amazon Bedrock Knowledge Base         │
├─────────────────────────────────────────┤
│ Output:                                 │
│ • Benefit Matches                       │
│ • Coverage Details                      │
│ • Eligibility Criteria                  │
│ • Alternative Procedures                │
└─────────────────────────────────────────┘
```

### 3. Sanskriti Liaison MCP Server
```
┌─────────────────────────────────────────┐
│        Sanskriti Liaison MCP            │
│        (bhasha-bridge-server)           │
│        Port: 8000                       │
├─────────────────────────────────────────┤
│ Tools:                                  │
│ • translateMedical(content, language)   │
│ • generateAnalogies(concept, culture)   │
│ • synthesizeVoice(text, language)       │
├─────────────────────────────────────────┤
│ Integrations:                           │
│ • Amazon Bedrock (Claude)               │
│ • Amazon Polly (Indian Voices)          │
│ • Cultural Context Database             │
├─────────────────────────────────────────┤
│ Output:                                 │
│ • Multilingual Translations             │
│ • Rural Analogies                       │
│ • Voice Audio (Hindi, Tamil, Marathi)   │
│ • Cultural Context                      │
└─────────────────────────────────────────┘
```

## Data Flow Sequence

### 1. Document Processing Flow
```
ASHA Worker → Dashboard → API Gateway → Lambda → S3 (Encrypted)
     ↓
EventBridge → Bedrock Agents → Lipi-Scan Scribe MCP
     ↓
Textract + Comprehend Medical → Clinical Entities → FHIR Resources
     ↓
HealthLake (ABDM Compliant)
```

### 2. Benefit Mapping Flow
```
Clinical Entities → Scheme Sarthi MCP → OpenSearch (PM-JAY Registry)
     ↓
Vector Search → Benefit Matches → Eligibility Validation
     ↓
Structured Benefit Information → DynamoDB (Session Storage)
```

### 3. Patient Communication Flow
```
Benefit Information → Sanskriti Liaison MCP → Bedrock Claude
     ↓
Contextual Translation + Rural Analogies → Amazon Polly
     ↓
Voice Audio (Regional Languages) → Patient Interface
```

## Key AWS Services Used

| Service | Purpose | Configuration |
|---------|---------|---------------|
| **Amazon Bedrock** | Multi-agent orchestration | Claude 3.5 Sonnet for translation |
| **Amazon ECS** | MCP server hosting | ARM64 containers, auto-scaling |
| **Amazon Textract** | OCR for handwritten docs | 95% accuracy target |
| **Amazon Comprehend Medical** | Clinical entity extraction | Indian medical terminology |
| **Amazon OpenSearch** | PM-JAY registry search | Vector embeddings, semantic search |
| **AWS HealthLake** | FHIR data storage | ABDM profile compliance |
| **Amazon Polly** | Voice synthesis | Indian accent voices (Kajal) |
| **Amazon Lex** | Voice interface | Multi-language support |
| **Amazon S3** | Document storage | KMS encryption, lifecycle policies |
| **Amazon DynamoDB** | Session management | Global tables for HA |
| **AWS KMS** | Encryption | HIPAA-compliant key management |
| **Amazon Cognito** | Authentication | ASHA worker identity management |
| **AWS WAF** | Security | DDoS protection, rate limiting |
| **Amazon CloudTrail** | Audit logging | Compliance monitoring |

## Security Architecture

### Data Protection
- **End-to-end encryption** with AWS KMS
- **PHI compliance** with HIPAA-equivalent controls
- **Access controls** with IAM roles and policies
- **Audit logging** for all medical data operations

### Network Security
- **VPC isolation** for MCP servers
- **Security groups** for service-to-service communication
- **WAF protection** against common attacks
- **API Gateway throttling** and rate limiting

### Compliance
- **ABDM FHIR** profile compliance
- **Indian data protection** regulation adherence
- **Medical device** software classification
- **Regular security** assessments and penetration testing

This architecture ensures scalability, security, and cultural appropriateness for rural healthcare delivery in India while maintaining compliance with national health infrastructure standards.