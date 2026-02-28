# Data Source Verification

## Overview

The Data Source Verification layer ensures that all benefit information returned by the Scheme Sarthi MCP server references verified NHA (National Health Authority) registry sources and prevents hallucinations or fabricated content.

## Requirements Addressed

- **Requirement 2.4**: The Scheme Sarthi SHALL only reference official NHA registry data to prevent hallucinations
- **Requirement 9.3**: When accessing benefit information, the Scheme_Sarthi SHALL only reference verified NHA registry data

## Architecture

### Components

1. **DataSourceVerifier**: Core verification service
2. **DataProvenance**: Tracks the origin and verification status of each benefit
3. **VerificationStatus**: Enum for verification states (VERIFIED, UNVERIFIED, FAILED)
4. **DataSource**: Enum for recognized data sources (NHA_REGISTRY, PMJAY_OFFICIAL, OPENSEARCH_INDEX)

### Integration Points

The verifier is integrated into:
- `BenefitMatcher.search_benefits()`: Verifies all direct and related benefits
- `BenefitMatcher.get_similar_procedures()`: Verifies alternative procedures
- `SarthiRegistryServer`: Adds verification metadata to all responses

## Features

### 1. Data Provenance Tracking

Each benefit is tracked with:
- Source identifier (e.g., NHA_REGISTRY, OPENSEARCH_INDEX)
- Source ID (package code)
- Retrieval timestamp
- Verification status
- Additional metadata

### 2. Benefit Structure Validation

Validates that benefits have:
- Valid package code (minimum 3 characters)
- Non-empty procedure name
- Positive package rate
- Valid hospital tier (primary, secondary, tertiary)
- Required specialty field

### 3. Automatic Filtering

Unverified or failed benefits are automatically filtered out before returning results to prevent hallucinated content.


### 4. Verification Metadata in Responses

All MCP tool responses include verification metadata:
```
=== DATA SOURCE VERIFICATION ===
Overall Status: VERIFIED
Verified Benefits: 5

All benefit data is sourced from verified NHA registry.
No fabricated or hallucinated content is included.
```

## Usage

### Verifying a Single Benefit

```python
from src.data_source_verifier import DataSourceVerifier, DataSource

verifier = DataSourceVerifier()
provenance = verifier.verify_benefit(benefit, DataSource.OPENSEARCH_INDEX)

if provenance.verification_status == VerificationStatus.VERIFIED:
    print("Benefit is verified")
```

### Verifying Benefit Matches

```python
verification_report = verifier.verify_benefit_matches(matches)
print(f"Verified: {verification_report['verified_count']}")
print(f"Failed: {verification_report['failed_count']}")
```

### Filtering Unverified Benefits

```python
verified_matches = verifier.filter_unverified_benefits(matches)
# Only contains benefits that passed verification
```

## Testing

Comprehensive unit tests cover:
- Verification of benefits from different sources
- Structure validation (invalid codes, rates, tiers)
- Benefit matches with mixed verification status
- Alternative procedures verification
- Provenance caching
- Metadata addition to responses

Run tests:
```bash
python -m pytest tests/test_data_source_verifier.py -v
```

## Security Guarantees

1. **No Hallucinations**: Only data from verified sources is returned
2. **Structure Validation**: All benefits must meet PM-JAY registry standards
3. **Provenance Tracking**: Every benefit's origin is tracked and auditable
4. **Automatic Filtering**: Unverified content is removed before delivery
5. **Transparent Reporting**: Users see verification status in responses

## Future Enhancements

- Real-time NHA registry sync validation
- Cryptographic signatures for benefit data
- Blockchain-based provenance tracking
- Enhanced metadata for audit trails
