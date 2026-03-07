# Lipi-Scan Scribe MCP Server

OCR and clinical entity extraction MCP server for SevaSetu Healthcare AI system.

## Overview

The Lipi-Scan Scribe is a Model Context Protocol (MCP) server that provides:
- Text extraction from handwritten medical documents using Amazon Textract
- Confidence scoring for extracted text
- Clinical entity identification (medications, diagnoses, procedures)
- Entity validation and verification

## Features

- **OCR Processing**: Extracts text from handwritten prescriptions, discharge summaries, and lab reports
- **Confidence Scoring**: Provides confidence scores for extracted text at both region and document levels
- **Handwritten Support**: Optimized for handwritten medical documents with 86% accuracy target
- **AWS Integration**: Uses Amazon Textract for OCR processing
- **MCP Protocol**: Implements Model Context Protocol for agent orchestration

## Architecture

### Components

1. **TextractService**: Handles Amazon Textract API integration
2. **MCP Server**: Implements MCP protocol with three tools:
   - `extract_text`: OCR text extraction from S3 documents
   - `identify_entities`: Clinical entity identification (placeholder for task 3.3)
   - `validate_extraction`: Entity validation (placeholder for task 3.3)

### Data Models

- `ExtractedText`: OCR results with confidence scores
- `TextRegion`: Individual text regions with bounding boxes
- `ClinicalEntities`: Collection of medical entities
- `Medication`, `Diagnosis`, `Procedure`: Specific entity types
- `ValidationResult`: Entity validation results

## Installation

### Prerequisites

- Python 3.11+
- AWS credentials configured
- Access to Amazon Textract service

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Set AWS credentials
export AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID>
export AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY>
export AWS_REGION=us-east-1

# Run the server
python -m src.server
```

### Docker Deployment

```bash
# Build ARM64 image
docker build --platform linux/arm64 -t lipi-scan-server:latest .

# Run container
docker run -p 8000:8000 \
  -e AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID> \
  -e AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY> \
  -e AWS_REGION=us-east-1 \
  lipi-scan-server:latest
```

## Usage

### MCP Tool: extract_text

Extracts text from a medical document stored in S3.

**Input:**
```json
{
  "document_id": "doc-12345",
  "s3_bucket": "sevasetu-documents",
  "s3_key": "uploads/prescription-001.jpg"
}
```

**Output:**
```
Text Extraction Results:
Document ID: doc-12345
Overall Confidence: 87.5%
Total Regions: 15

Extracted Text:
[Full extracted text content]

Region Details:
1. Page 1 (confidence: 89.2%): Patient Name: Rajesh Kumar
2. Page 1 (confidence: 85.3%): Age: 45 years
...
```

### MCP Tool: identify_entities

Identifies clinical entities from extracted text.

**Note:** Full implementation coming in task 3.3 with Amazon Comprehend Medical integration.

### MCP Tool: validate_extraction

Validates extracted clinical entities for completeness and accuracy.

**Note:** Full implementation coming in task 3.3.

## Configuration

### Environment Variables

- `AWS_REGION`: AWS region for Textract service (default: us-east-1)
- `AWS_ACCESS_KEY_ID`: AWS access key
- `AWS_SECRET_ACCESS_KEY`: AWS secret key

## Testing

```bash
# Run unit tests
pytest tests/

# Run with coverage
pytest --cov=src tests/
```

## Performance

- **OCR Processing**: Target 30 seconds for standard documents (Requirement 10.1)
- **Accuracy**: 86% accuracy on handwritten medical documents
- **Confidence Threshold**: Minimum 95% confidence for production use (Property 1)

## Requirements Mapping

This implementation addresses:
- **Requirement 1.1**: OCR extraction with 95% accuracy target
- **Property 1**: OCR Accuracy Threshold validation
- **Design Section 2**: Lipi-Scan Scribe MCP Server specification

## Next Steps

- **Task 3.2**: Property-based testing for OCR accuracy
- **Task 3.3**: Amazon Comprehend Medical integration for entity extraction
- **Task 3.4**: Property testing for entity extraction completeness
- **Task 3.5**: Medical code mapping (ICD-10, SNOMED)
- **Task 3.6**: Property testing for code mapping consistency

## License

Part of the SevaSetu Healthcare AI system.
