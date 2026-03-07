# Scheme Sarthi MCP Server

RAG-based benefit mapping MCP server for SevaSetu Healthcare AI system.

## Overview

The Scheme Sarthi is a Model Context Protocol (MCP) server that provides:
- Semantic search against PM-JAY national benefit registry using Amazon OpenSearch
- Benefit matching for ICD-10 and SNOMED medical codes
- Eligibility validation for patients
- Similar procedure suggestions for unmatched codes

## Features

- **Semantic Search**: Vector embeddings for intelligent benefit matching
- **PM-JAY Registry**: Complete national benefit registry with real-time sync
- **Medical Code Support**: ICD-10 and SNOMED code queries
- **Eligibility Validation**: Patient eligibility checking against benefit criteria
- **Alternative Suggestions**: Related covered procedures when no direct match exists
- **MCP Protocol**: Implements Model Context Protocol for agent orchestration

## Architecture

### Components

1. **OpenSearchService**: Handles Amazon OpenSearch integration for benefit registry
2. **BenefitMatcher**: Matches medical codes to PM-JAY benefits
3. **EligibilityValidator**: Validates patient eligibility for benefits
4. **MCP Server**: Implements MCP protocol with three tools:
   - `search_benefits`: Search for benefits by medical codes
   - `validate_eligibility`: Validate patient eligibility for benefits
   - `get_similar_procedures`: Find alternative covered procedures

### Data Models

- `MedicalCodes`: ICD-10, SNOMED, and procedure codes
- `Benefit`: PM-JAY benefit package details
- `BenefitMatches`: Collection of direct and related benefit matches
- `EligibilityResult`: Patient eligibility validation results
- `AlternativeProcedures`: Similar covered procedures

## Installation

### Prerequisites

- Python 3.11+
- AWS credentials configured
- Access to Amazon OpenSearch service
- PM-JAY registry data loaded in OpenSearch

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Set AWS credentials
export AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID>
export AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY>
export AWS_REGION=us-east-1
export OPENSEARCH_ENDPOINT=<YOUR_OPENSEARCH_ENDPOINT>

# Run the server
python -m src.server
```

### Docker Deployment

```bash
# Build ARM64 image
docker build --platform linux/arm64 -t sarthi-registry-server:latest .

# Run container
docker run -p 8000:8000 \
  -e AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID> \
  -e AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY> \
  -e AWS_REGION=us-east-1 \
  -e OPENSEARCH_ENDPOINT=<YOUR_OPENSEARCH_ENDPOINT> \
  sarthi-registry-server:latest
```

## Usage

### MCP Tool: search_benefits

Search for PM-JAY benefits matching medical codes.

**Input:**
```json
{
  "icd10_codes": ["E11.9", "I10"],
  "snomed_codes": ["44054006"],
  "procedure_codes": ["CABG001"]
}
```

**Output:**
```
Benefit Search Results:
Query: 2 ICD-10 codes, 1 SNOMED codes, 1 procedure codes

=== DIRECT MATCHES (2) ===
1. Coronary Artery Bypass Grafting (CABG)
   Package Code: CABG001
   Package Rate: ₹150,000
   Pre-auth Required: Yes
   Hospital Tier: Tertiary
   Specialty: Cardiology

2. Diabetes Management Package
   Package Code: DM001
   Package Rate: ₹25,000
   Pre-auth Required: No
   Hospital Tier: Secondary
   Specialty: Endocrinology

=== RELATED BENEFITS (1) ===
...

Total Coverage: ₹175,000
```

### MCP Tool: validate_eligibility

Validate patient eligibility for specific benefits.

**Input:**
```json
{
  "patient_id": "ABHA-1234567890",
  "benefits": {
    "direct_matches": [...],
    "related_benefits": [...]
  }
}
```

**Output:**
```
Eligibility Validation Results:
Patient ID: ABHA-1234567890

=== ELIGIBLE BENEFITS (2) ===
1. Coronary Artery Bypass Grafting (CABG)
   Status: ✓ ELIGIBLE
   Coverage: ₹150,000

2. Diabetes Management Package
   Status: ✓ ELIGIBLE
   Coverage: ₹25,000

Total Eligible Coverage: ₹175,000
```

### MCP Tool: get_similar_procedures

Find alternative covered procedures when no direct match exists.

**Input:**
```json
{
  "procedure": "Advanced cardiac imaging"
}
```

**Output:**
```
Similar Procedures:
Query: "Advanced cardiac imaging"

=== ALTERNATIVE PROCEDURES (3) ===
1. Cardiac CT Angiography (Similarity: 92%)
   Package Rate: ₹15,000
   Pre-auth Required: Yes

2. Echocardiography (Similarity: 85%)
   Package Rate: ₹5,000
   Pre-auth Required: No

3. Stress Test (Similarity: 78%)
   Package Rate: ₹3,000
   Pre-auth Required: No
```

## Configuration

### Environment Variables

- `AWS_REGION`: AWS region for OpenSearch service (default: us-east-1)
- `AWS_ACCESS_KEY_ID`: AWS access key
- `AWS_SECRET_ACCESS_KEY`: AWS secret key
- `OPENSEARCH_ENDPOINT`: OpenSearch domain endpoint
- `OPENSEARCH_INDEX`: Index name for PM-JAY registry (default: pmjay-benefits)

## Testing

```bash
# Run unit tests
pytest tests/

# Run with coverage
pytest --cov=src tests/
```

## Performance

- **Benefit Query**: Target 5 seconds for benefit searches (Requirement 10.2)
- **Semantic Search**: Vector embeddings for accurate matching
- **Real-time Sync**: Automatic updates from NHA registry

## Requirements Mapping

This implementation addresses:
- **Requirement 2.1**: Query PM-JAY national benefit registry
- **Requirement 2.2**: Return coverage details with costs and eligibility
- **Requirement 2.3**: Suggest related covered procedures
- **Requirement 2.4**: Only reference verified NHA registry data
- **Property 5**: Benefit Registry Query Completeness
- **Property 6**: Benefit Fallback Suggestions
- **Property 7**: Verified Data Source Integrity

## Next Steps

- **Task 5.2**: Property-based testing for benefit registry queries
- **Task 5.3**: Implement benefit matching and eligibility validation
- **Task 5.4**: Property testing for benefit fallback
- **Task 5.5**: Implement data source verification
- **Task 5.6**: Property testing for data integrity

## License

Part of the SevaSetu Healthcare AI system.
