# SevaSetu Healthcare AI - Document Ingestion Service

Production-grade healthcare AI system for transforming physical medical records into actionable insurance benefits and empathetic patient education for rural India.

## 🎉 System Ready! Start Here

**Your system is configured with real AWS services!**

👉 **[START HERE - Quick Start Guide](./START_HERE.md)** 👈

### Current Status

| Service | Status | Mode |
|---------|--------|------|
| Amazon Textract | ✅ Ready | Real AWS |
| Comprehend Medical | ✅ Ready | Real AWS |
| Amazon Bedrock | ✅ Ready | Real AWS |
| Amazon Polly | ✅ Ready | Real AWS |
| Amazon OpenSearch | 🔄 Mock | 5 sample benefits |

**4 out of 5 services using real AWS!** OpenSearch uses mock data (optional to deploy).

## Quick Start (4 Commands)

```powershell
# 1. Start backend API server
.\start-backend.bat

# 2. Start dashboard (new terminal)
cd dashboard
npm run dev

# 3. Open browser
# http://localhost:5173
```

**Important**: You need BOTH the backend server AND the dashboard running!

## 📚 Documentation

### Getting Started
- **[START HERE](./START_HERE.md)** - Quick start guide (read this first!)
- [AWS Integration Status](./AWS_INTEGRATION_STATUS.md) - What's working now
- [Quick AWS Setup](./QUICK_AWS_SETUP.md) - 5-minute setup

### Detailed Guides
- [AWS Integration Guide](./AWS_INTEGRATION_GUIDE.md) - Comprehensive guide
- [AWS Setup README](./AWS_SETUP_README.md) - Detailed setup
- [AWS Troubleshooting](./AWS_TROUBLESHOOTING.md) - Common issues
- [AWS Integration Summary](./AWS_INTEGRATION_SUMMARY.md) - What changed
- [AWS Integration Checklist](./AWS_INTEGRATION_CHECKLIST.md) - Track progress

## Architecture

This implementation provides the Document Ingestion Service, which is the entry point for medical documents in the SevaSetu system.

### Components

1. **S3 Document Storage**
   - Server-side encryption using AWS KMS
   - Versioning enabled for audit trail
   - Lifecycle policies for cost optimization
   - Block all public access for PHI protection

2. **Lambda Upload Handler**
   - Validates document format and quality
   - Extracts metadata from uploaded files
   - Publishes events to EventBridge for processing pipeline

3. **EventBridge Integration**
   - Event bus for decoupled processing pipeline
   - Enables downstream services to react to document uploads

### Security Features

- **Encryption at Rest**: All documents encrypted with KMS
- **Encryption in Transit**: SSL/TLS enforced for all S3 operations
- **Access Control**: IAM roles with least-privilege permissions
- **Audit Logging**: S3 access logs and CloudWatch logs enabled
- **Compliance**: HIPAA-equivalent security controls

## Prerequisites

- Node.js 18+ and npm
- AWS CLI configured with appropriate credentials
- AWS CDK CLI: `npm install -g aws-cdk`
- TypeScript: `npm install -g typescript`

## Installation

```bash
# Install dependencies
npm install

# Build TypeScript code
npm run build

# Bootstrap CDK (first time only)
cdk bootstrap
```

## Deployment

### Deploy to Development Environment

```bash
cdk deploy --context environment=dev
```

### Deploy to Production Environment

```bash
cdk deploy --context environment=prod
```

### View Deployment Outputs

After deployment, note the outputs:
- `DocumentBucketName`: S3 bucket for document uploads
- `EventBusName`: EventBridge event bus name
- `UploadHandlerArn`: Lambda function ARN

## Usage

### Document Upload Structure

Documents must be uploaded to S3 with the following key structure:

```
uploads/{patientId}/{documentType}/{documentId}/{filename}
```

**Document Types:**
- `prescription`: Medical prescriptions
- `discharge_summary`: Hospital discharge summaries
- `lab_report`: Laboratory test reports

**Example:**
```
uploads/ABHA-1234567890/prescription/doc-uuid-123/prescription.jpg
```

### Supported Formats

- JPEG images (`.jpg`, `.jpeg`)
- PNG images (`.png`)
- PDF documents (`.pdf`)

Maximum file size: 10MB

### Upload with AWS CLI

```bash
aws s3 cp prescription.jpg \
  s3://sevasetu-documents-dev-{account-id}/uploads/ABHA-1234567890/prescription/doc-uuid-123/prescription.jpg \
  --metadata uploaded-by=asha-worker-123
```

### Upload with AWS SDK

```typescript
import { S3Client, PutObjectCommand } from '@aws-sdk/client-s3';

const s3Client = new S3Client({});

await s3Client.send(new PutObjectCommand({
  Bucket: 'sevasetu-documents-dev-{account-id}',
  Key: 'uploads/ABHA-1234567890/prescription/doc-uuid-123/prescription.jpg',
  Body: fileBuffer,
  ContentType: 'image/jpeg',
  Metadata: {
    'uploaded-by': 'asha-worker-123'
  }
}));
```

## Document Processing Flow

1. **Upload**: ASHA worker uploads document to S3
2. **Trigger**: S3 event triggers Lambda function
3. **Validation**: Lambda validates format, size, and quality
4. **Metadata Extraction**: Lambda extracts file metadata
5. **Event Publishing**: Lambda publishes event to EventBridge
6. **Pipeline Processing**: Downstream services process the document

## EventBridge Event Schema

```json
{
  "eventType": "document.uploaded",
  "documentId": "doc-uuid-123",
  "patientId": "ABHA-1234567890",
  "documentType": "prescription",
  "s3Bucket": "sevasetu-documents-dev-123456789",
  "s3Key": "uploads/ABHA-1234567890/prescription/doc-uuid-123/prescription.jpg",
  "uploadedBy": "asha-worker-123",
  "timestamp": "2024-01-15T10:30:00.000Z",
  "metadata": {
    "fileName": "prescription.jpg",
    "fileSize": 245678,
    "mimeType": "image/jpeg",
    "uploadTimestamp": "2024-01-15T10:30:00.000Z",
    "checksum": "d41d8cd98f00b204e9800998ecf8427e"
  }
}
```

## Monitoring

### CloudWatch Logs

Lambda logs are available in CloudWatch:
```bash
aws logs tail /aws/lambda/sevasetu-document-upload-dev --follow
```

### S3 Access Logs

S3 access logs are stored in the bucket under `access-logs/` prefix.

### Metrics

Key metrics to monitor:
- Lambda invocations and errors
- S3 upload success/failure rates
- EventBridge event delivery
- Document validation failure rate

## Testing

```bash
# Run unit tests
npm test

# Run with coverage
npm test -- --coverage
```

## Clean Up

To remove all resources:

```bash
cdk destroy --context environment=dev
```

**Warning**: In production, S3 bucket and KMS key are retained by default to prevent data loss.

## Requirements Mapping

This implementation satisfies the following requirements:

- **Requirement 1.1**: Document upload and preprocessing
- **Requirement 7.1**: Encryption at rest and in transit
- **Requirement 7.2**: Access controls and audit logging

## Next Steps

After deploying the Document Ingestion Service:

1. Implement Lipi-Scan Scribe MCP Server (Task 3.1)
2. Add property-based tests for encryption compliance (Task 2.2)
3. Enhance document format validation (Task 2.3)

## License

Copyright © 2024 SevaSetu Healthcare AI
