# AWS Integration Guide

This guide explains how to integrate SevaSetu with real AWS services.

## Prerequisites

1. AWS Account with appropriate permissions
2. AWS CLI configured with credentials
3. Node.js and npm installed
4. Python 3.9+ installed
5. AWS CDK installed: `npm install -g aws-cdk`

## AWS Services Used

- **Amazon Textract**: OCR for medical document text extraction
- **Amazon Comprehend Medical**: Clinical entity extraction
- **Amazon Bedrock**: Translation and cultural context generation
- **Amazon Polly**: Text-to-speech for voice synthesis
- **Amazon OpenSearch**: PM-JAY benefit registry search
- **Amazon S3**: Document storage
- **Amazon EventBridge**: Event-driven processing

## Step 1: Configure AWS Credentials

Update the `.env` files in each MCP server with your AWS credentials:

```bash
AWS_REGION=us-east-1  # or your preferred region
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
```

**Security Note**: For production, use IAM roles instead of hardcoded credentials.

## Step 2: Deploy Infrastructure

### 2.1 Bootstrap CDK (first time only)

```bash
cdk bootstrap aws://ACCOUNT-ID/REGION
```

### 2.2 Deploy Document Ingestion Stack

```bash
cd infrastructure
npm install
cdk deploy SevasetuDocumentIngestionStack-dev
```

This creates:
- S3 bucket for document storage
- Lambda function for document processing
- EventBridge event bus
- KMS encryption key

### 2.3 Deploy OpenSearch Stack

```bash
cdk deploy SevasetuOpenSearchStack-dev
```

This creates:
- OpenSearch domain for PM-JAY benefits
- VPC configuration
- IAM policies

**Note**: OpenSearch deployment takes 15-20 minutes.

### 2.4 Get OpenSearch Endpoint

After deployment completes:

```bash
aws cloudformation describe-stacks \
  --stack-name SevasetuOpenSearchStack-dev \
  --query "Stacks[0].Outputs[?OutputKey=='OpenSearchDomainEndpoint'].OutputValue" \
  --output text
```

Update `mcp-servers/sarthi-registry-server/.env`:

```bash
OPENSEARCH_ENDPOINT=your-actual-endpoint.us-east-1.es.amazonaws.com
```

## Step 3: Enable AWS Services

### 3.1 Enable Amazon Bedrock Models

1. Go to AWS Console → Amazon Bedrock
2. Navigate to "Model access"
3. Request access to:
   - Anthropic Claude 3 Sonnet
   - Amazon Titan Embeddings

**Note**: Model access approval may take a few minutes.

### 3.2 Verify Service Quotas

Check service quotas for:
- Textract: Document processing limits
- Comprehend Medical: API call limits
- Bedrock: Token limits
- Polly: Character limits

## Step 4: Load PM-JAY Benefit Data

### 4.1 Prepare Benefit Data

Create a JSON file with PM-JAY benefits (or use sample data):

```json
[
  {
    "package_code": "PKG001",
    "package_name": "Diabetes Management Package",
    "procedure_code": "PROC001",
    "procedure_name": "Diabetes Consultation",
    "package_rate": 5000.0,
    "icd10_mapping": ["E11.9"],
    "snomed_mapping": ["44054006"]
  }
]
```

### 4.2 Load Data into OpenSearch

```bash
cd mcp-servers/sarthi-registry-server
python scripts/load_sample_data.py
```

## Step 5: Update Environment Configuration

### 5.1 Disable Mock Mode

Update all `.env` files:

```bash
MOCK_MODE=false
```

### 5.2 Configure Service-Specific Settings

**lipi-scan-server/.env**:
```bash
TEXTRACT_MIN_CONFIDENCE=0.70
TEXTRACT_MAX_PAGES=50
```

**sanskriti-liaison-server/.env**:
```bash
BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
POLLY_VOICE_ID_HINDI=Kajal
```

**sarthi-registry-server/.env**:
```bash
OPENSEARCH_ENDPOINT=your-endpoint.us-east-1.es.amazonaws.com
OPENSEARCH_INDEX=pmjay-benefits
```

## Step 6: Test Integration

### 6.1 Test Textract Service

```bash
cd mcp-servers/lipi-scan-server
python -m pytest tests/test_textract_service.py -v
```

### 6.2 Test Comprehend Medical

```bash
python -m pytest tests/test_comprehend_medical_service.py -v
```

### 6.3 Test Bedrock Translation

```bash
cd ../sanskriti-liaison-server
python -m pytest tests/test_translation.py -v
```

### 6.4 Test OpenSearch

```bash
cd ../sarthi-registry-server
python scripts/test_mcp_server.py
```

## Step 7: Start MCP Servers

```bash
# Start all servers
./start-servers.bat  # Windows
# or
./start-servers.sh   # Linux/Mac
```

## Step 8: Verify Dashboard Integration

1. Start the dashboard:
```bash
cd dashboard
npm run dev
```

2. Upload a test medical document
3. Verify:
   - Document appears in dashboard
   - OCR extraction works
   - Clinical entities are extracted
   - Benefits are matched

## Cost Optimization

### Development Environment

- Use `t3.small.search` for OpenSearch
- Enable S3 lifecycle policies
- Use on-demand pricing for Lambda
- Set CloudWatch log retention to 7 days

### Production Environment

- Use Reserved Instances for OpenSearch
- Enable S3 Intelligent-Tiering
- Use Provisioned Concurrency for Lambda
- Implement caching with CloudFront

## Monitoring

### CloudWatch Dashboards

Create dashboards for:
- Textract API calls and errors
- Comprehend Medical processing time
- Bedrock token usage
- OpenSearch query performance
- Lambda execution metrics

### Alarms

Set up alarms for:
- High error rates (> 5%)
- Slow response times (> 3s)
- Service quota limits (> 80%)
- Cost anomalies

## Security Best Practices

1. **Use IAM Roles**: Replace hardcoded credentials with IAM roles
2. **Enable Encryption**: All data encrypted at rest and in transit
3. **VPC Configuration**: Deploy OpenSearch in private subnet
4. **API Gateway**: Add authentication for MCP servers
5. **Secrets Manager**: Store sensitive configuration
6. **CloudTrail**: Enable audit logging
7. **GuardDuty**: Enable threat detection

## Troubleshooting

### Textract Errors

**Error**: `AccessDeniedException`
- **Solution**: Add Textract permissions to IAM role

**Error**: `ProvisionedThroughputExceededException`
- **Solution**: Implement exponential backoff retry

### Bedrock Errors

**Error**: `ModelNotAvailableException`
- **Solution**: Request model access in Bedrock console

**Error**: `ThrottlingException`
- **Solution**: Implement rate limiting

### OpenSearch Errors

**Error**: `Connection timeout`
- **Solution**: Check security group rules and VPC configuration

**Error**: `403 Forbidden`
- **Solution**: Update access policy with correct IAM role

## Next Steps

1. Set up CI/CD pipeline for automated deployments
2. Implement comprehensive monitoring and alerting
3. Configure auto-scaling for production workloads
4. Set up disaster recovery and backup procedures
5. Implement cost allocation tags for billing

## Support

For issues or questions:
- Check AWS service health dashboard
- Review CloudWatch logs
- Contact AWS Support (if applicable)
- Refer to service-specific documentation

## References

- [AWS Textract Documentation](https://docs.aws.amazon.com/textract/)
- [AWS Comprehend Medical Documentation](https://docs.aws.amazon.com/comprehend-medical/)
- [Amazon Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [Amazon OpenSearch Documentation](https://docs.aws.amazon.com/opensearch-service/)
- [AWS CDK Documentation](https://docs.aws.amazon.com/cdk/)
