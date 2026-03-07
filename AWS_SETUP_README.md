# AWS Integration Setup - Quick Start

This guide provides a quick start for integrating SevaSetu with real AWS services.

## Prerequisites

✅ AWS Account with admin access  
✅ AWS CLI installed and configured  
✅ Node.js 18+ and npm  
✅ Python 3.9+  
✅ AWS CDK installed: `npm install -g aws-cdk`

## Quick Setup (Automated)

### Windows

```bash
setup-aws-integration.bat
```

### Linux/Mac

```bash
chmod +x setup-aws-integration.sh
./setup-aws-integration.sh
```

The automated script will:
1. ✅ Verify AWS credentials
2. ✅ Check Bedrock model access
3. ✅ Deploy infrastructure (S3, Lambda, OpenSearch)
4. ✅ Configure environment files
5. ✅ Load sample PM-JAY benefit data
6. ✅ Run integration tests

## Manual Setup

If you prefer manual setup, follow these steps:

### 1. Configure AWS Credentials

```bash
aws configure
```

Enter your:
- AWS Access Key ID
- AWS Secret Access Key
- Default region (e.g., `us-east-1`)
- Output format: `json`

### 2. Enable Bedrock Models

1. Go to [AWS Bedrock Console](https://console.aws.amazon.com/bedrock/)
2. Navigate to "Model access"
3. Request access to:
   - ✅ Anthropic Claude 3 Sonnet
   - ✅ Amazon Titan Embeddings

### 3. Deploy Infrastructure

```bash
cd infrastructure
npm install

# Bootstrap CDK (first time only)
cdk bootstrap

# Deploy stacks
cdk deploy SevasetuDocumentIngestionStack-dev
cdk deploy SevasetuOpenSearchStack-dev  # Takes 15-20 minutes
```

### 4. Get OpenSearch Endpoint

```bash
aws cloudformation describe-stacks \
  --stack-name SevasetuOpenSearchStack-dev \
  --query "Stacks[0].Outputs[?OutputKey=='OpenSearchDomainEndpoint'].OutputValue" \
  --output text
```

### 5. Update Environment Files

Update `.env` files in each MCP server:

**mcp-servers/lipi-scan-server/.env**:
```bash
MOCK_MODE=false
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID>
AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY>
```

**mcp-servers/sanskriti-liaison-server/.env**:
```bash
MOCK_MODE=false
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
```

**mcp-servers/sarthi-registry-server/.env**:
```bash
MOCK_MODE=false
OPENSEARCH_ENDPOINT=<YOUR_OPENSEARCH_ENDPOINT>
```

### 6. Load PM-JAY Benefit Data

```bash
cd mcp-servers/sarthi-registry-server
python scripts/load_sample_data.py
```

### 7. Test Integration

```bash
# Test Textract
cd mcp-servers/lipi-scan-server
python -m pytest tests/test_textract_service.py -v

# Test Bedrock
cd ../sanskriti-liaison-server
python -m pytest tests/test_translation.py -v

# Test OpenSearch
cd ../sarthi-registry-server
python scripts/test_mcp_server.py
```

## Verify Setup

### 1. Start MCP Servers

```bash
# Windows
start-servers.bat

# Linux/Mac
./start-servers.sh
```

### 2. Start Dashboard

```bash
cd dashboard
npm install
npm run dev
```

### 3. Test Document Upload

1. Open dashboard at http://localhost:5173
2. Login with test credentials
3. Upload a medical document
4. Verify:
   - ✅ Document appears in dashboard
   - ✅ OCR text extraction works
   - ✅ Clinical entities extracted
   - ✅ PM-JAY benefits matched

## AWS Services Used

| Service | Purpose | Cost Estimate (Dev) |
|---------|---------|---------------------|
| Amazon Textract | OCR for medical documents | ~$1.50 per 1000 pages |
| Comprehend Medical | Clinical entity extraction | ~$0.01 per 100 units |
| Amazon Bedrock | Translation & AI | ~$0.003 per 1K tokens |
| Amazon Polly | Text-to-speech | ~$4 per 1M characters |
| Amazon OpenSearch | Benefit registry search | ~$20-50/month |
| Amazon S3 | Document storage | ~$0.023 per GB |
| AWS Lambda | Document processing | ~$0.20 per 1M requests |

**Estimated monthly cost for development**: $50-100

## Troubleshooting

### Issue: "AccessDeniedException" from Textract

**Solution**: Add Textract permissions to your IAM user/role:

```json
{
  "Effect": "Allow",
  "Action": [
    "textract:DetectDocumentText",
    "textract:AnalyzeDocument"
  ],
  "Resource": "*"
}
```

### Issue: "ModelNotAvailableException" from Bedrock

**Solution**: Request model access in Bedrock console (takes a few minutes)

### Issue: OpenSearch connection timeout

**Solution**: 
1. Check security group allows your IP
2. Verify VPC configuration
3. Update access policy with your IAM role

### Issue: "ThrottlingException"

**Solution**: Implement exponential backoff or request quota increase

## Security Best Practices

🔒 **For Production**:

1. Use IAM roles instead of access keys
2. Enable CloudTrail for audit logging
3. Use AWS Secrets Manager for credentials
4. Deploy OpenSearch in private VPC
5. Enable GuardDuty for threat detection
6. Use KMS for encryption
7. Implement least privilege IAM policies

## Cost Optimization

💰 **Tips**:

1. Use S3 Intelligent-Tiering for documents
2. Set CloudWatch log retention to 7 days
3. Use Reserved Instances for OpenSearch (production)
4. Enable S3 lifecycle policies
5. Monitor usage with AWS Cost Explorer
6. Set up billing alarms

## Monitoring

📊 **CloudWatch Dashboards**:

Create dashboards for:
- Textract API calls and errors
- Comprehend Medical processing time
- Bedrock token usage
- OpenSearch query performance
- Lambda execution metrics
- S3 storage usage

## Next Steps

1. ✅ Review [AWS_INTEGRATION_GUIDE.md](./AWS_INTEGRATION_GUIDE.md) for detailed documentation
2. ✅ Set up CI/CD pipeline
3. ✅ Configure monitoring and alerting
4. ✅ Implement auto-scaling
5. ✅ Set up disaster recovery

## Support

- 📖 [AWS Textract Docs](https://docs.aws.amazon.com/textract/)
- 📖 [AWS Comprehend Medical Docs](https://docs.aws.amazon.com/comprehend-medical/)
- 📖 [Amazon Bedrock Docs](https://docs.aws.amazon.com/bedrock/)
- 📖 [Amazon OpenSearch Docs](https://docs.aws.amazon.com/opensearch-service/)

## Clean Up

To avoid charges, delete resources when done:

```bash
cd infrastructure
cdk destroy SevasetuOpenSearchStack-dev
cdk destroy SevasetuDocumentIngestionStack-dev
```

**Note**: This will permanently delete all data!
