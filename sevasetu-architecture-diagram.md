# SevaSetu Healthcare AI - System Architecture

## High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              SevaSetu Healthcare AI                              │
│                          Multi-Agent Orchestration System                       │
└─────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐    ┌─────────────────┐
│   ASHA Worker   │    │ Rural Patient   │
│   (Mobile)      │    │  (Voice-First)  │
└─────────┬───────┘    └─────────┬───────┘
          │                      │
          ▼                      ▼
┌─────────────────┐    ┌─────────────────┐
│ ASHA Dashboard  │    │ Voice Interface │
│  (React PWA)    │    │ (WebRTC + Lex)  │
└─────────┬───────┘    └─────────┬───────┘
          │                      │
          └──────────┬───────────┘
                     ▼
            ┌─────────────────┐
            │  Amazon API     │
            │    Gateway      │
            └─────────┬───────┘
                     │
            ┌─────────▼───────┐
            │ Amazon Cognito  │
            │ (Authentication)│
            └─────────┬───────┘
                     │
┌────────────────────▼────────────────────┐
│          Document Ingestion             │
│  ┌─────────────┐  ┌─────────────────┐   │
│  │ Amazon S3   │  │ Lambda Function │   │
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
│  │              MCP Servers                        │    │
│  │                                                 │    │
│  │ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ │    │
│  │ │Lipi-Scan    │ │Scheme-Sarthi│ │Sanskriti    │ │    │
│  │ │Scribe       │ │(RAG Benefit │ │Liaison      │ │    │
│  │ │(OCR+Entity  │ │ Mapping)    │ │(Translation │ │    │
│  │ │Extraction)  │ │             │ │ + Voice)    │ │    │
│  │ └─────┬───────┘ └─────┬───────┘ └─────┬───────┘ │    │
│  └───────┼───────────────┼───────────────┼─────────┘    │
└──────────┼───────────────┼───────────────┼──────────────┘
           │               │               │
┌──────────▼───────────────▼───────────────▼──────────────┐
│                 AI/ML Services                          │
│                                                         │
│ ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐ │
│ │ Amazon      │ │ Amazon      │ │ Amazon Polly        │ │
│ │ Textract    │ │ Comprehend  │ │ (Voice Synthesis    │ │
│ │ (OCR)       │ │ Medical     │ │ Indian Accents)     │ │
│ └─────────────┘ │ (Clinical   │ └─────────────────────┘ │
│                 │ Entities)   │                         │
│ ┌─────────────┐ └─────────────┘ ┌─────────────────────┐ │
│ │ Amazon Lex  │                 │ Amazon Bedrock      │ │
│ │ (Voice      │                 │ (Claude for         │ │
│ │ Commands)   │                 │ Translation)        │ │
│ └─────────────┘                 └─────────────────────┘ │
└─────────────────────────────────────────────────────────┘
           │               │               │
┌──────────▼───────────────▼───────────────▼──────────────┐
│                 Data Layer                              │
│                                                         │
│ ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐ │
│ │ Amazon      │ │ AWS         │ │ Amazon DynamoDB     │ │
│ │ OpenSearch  │ │ HealthLake  │ │ (Session            │ │
│ │ (PM-JAY     │ │ (FHIR       │ │ Management)         │ │
│ │ Registry)   │ │ Resources)  │ └─────────────────────┘ │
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
│ │ Benefits)   │ │ Records)            │ │
│ └─────────────┘ └─────────────────────┘ │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│              Security & Compliance                      │
│                                                         │
│ ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐ │
│ │ AWS KMS     │ │ AWS WAF     │ │ AWS CloudTrail      │ │
│ │ (Encryption)│ │ (Protection)│ │ (Audit Logging)     │ │
│ └─────────────┘ └─────────────┘ └─────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

## Data Flow Description

### 1. Document Upload Flow
```
ASHA Worker → Dashboard → API Gateway → Lambda → S3 (Encrypted) → EventBridge → Bedrock Agents
```

### 2. Multi-Agent Processing Flow
```
Bedrock Agents → Lipi-Scan Scribe → Textract + Comprehend Medical → Clinical Entities
                ↓
Bedrock Agents → Scheme-Sarthi → OpenSearch (PM-JAY) → Benefit Matches
                ↓
Bedrock Agents → Sanskriti Liaison → Bedrock Claude + Polly → Translated Voice Content
```

### 3. Patient Voice Interaction Flow
```
Patient → Voice Interface → Amazon Lex → API Gateway → Bedrock Agents → Sanskriti Liaison → Polly → Audio Response
```

### 4. FHIR Data Flow
```
Clinical Entities → FHIR Validation → AWS HealthLake → ABDM Integration
```

## Key Architectural Principles

### 1. **Multi-Agent Orchestration**
- **Amazon Bedrock Agents** coordinate three specialized MCP servers
- Each agent has a specific domain expertise (OCR, Benefits, Translation)
- Agents communicate through standardized MCP protocol

### 2. **Serverless & Scalable**
- **AWS Lambda** for event-driven processing
- **Amazon ECS** for MCP server hosting
- **Auto-scaling** based on demand

### 3. **AI-First Design**
- **Amazon Textract** for handwritten document OCR
- **Amazon Comprehend Medical** for clinical entity extraction
- **Amazon Bedrock Claude** for contextual translation
- **Amazon Polly** for empathetic voice synthesis

### 4. **Security & Compliance**
- **End-to-end encryption** with AWS KMS
- **HIPAA-level security** for PHI protection
- **Audit logging** with CloudTrail
- **Access controls** with IAM and Cognito

### 5. **Offline-First**
- **Progressive Web App** with service workers
- **Local caching** of essential data
- **Automatic synchronization** when connectivity restored

### 6. **FHIR Compliance**
- **ABDM FHIR profiles** for interoperability
- **AWS HealthLake** for FHIR resource management
- **Real-time validation** against ABDM specifications

### 7. **Cultural Sensitivity**
- **Rural analogies** for medical concepts
- **Regional language support** (Hindi, Tamil, Marathi)
- **Empathetic voice synthesis** with Indian accents
- **Cultural context awareness** in translations

## Technology Stack Summary

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Frontend** | React PWA, WebRTC | Mobile-first interfaces |
| **API** | Amazon API Gateway | Secure API management |
| **Authentication** | Amazon Cognito | User authentication |
| **Orchestration** | Amazon Bedrock Agents | Multi-agent coordination |
| **Compute** | AWS Lambda, Amazon ECS | Serverless processing |
| **AI/ML** | Textract, Comprehend, Bedrock, Polly, Lex | Specialized AI services |
| **Data** | S3, HealthLake, OpenSearch, DynamoDB | Multi-modal data storage |
| **Security** | KMS, WAF, CloudTrail, IAM | Comprehensive security |
| **Integration** | EventBridge, MCP Protocol | Event-driven architecture |

This architecture ensures scalability, security, and cultural appropriateness for rural healthcare delivery in India.