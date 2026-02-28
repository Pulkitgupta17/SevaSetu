# SevaSetu Document Ingestion Service - Deployment Guide

## Prerequisites

### AWS Account Setup

1. **AWS Account**: Active AWS account with appropriate permissions
2. **IAM User/Role**: IAM user or role with the following permissions:
   - CloudFormation (full access)
   - S3 (full access)
   - Lambda (full access)
   - KMS (full access)
   - EventBridge (full access)
   - IAM (role creation and policy attachment)
   - CloudWatch Logs (full access)

3. **AWS CLI Configuration**:
```bash
aws configure
# Enter your AWS Access Key ID
# Enter your AWS Secret Access Key
# Enter default region: ap-south-1 (Mumbai, India)
# Enter default output format: json
```

### Local Development Setup

1. **Node.js**: Version 18 or higher
```bash
node --version  # Should be v18.x or higher
```

2. **AWS CDK CLI**:
```bash
npm install -g aws-cdk
cdk --version  # Should be 2.140.0 or higher
```

3. **TypeScript**:
```bash
npm install -g typescript
tsc --version  # Should be 5.x or higher
```

## Installation

### 1. Clone and Install Dependencies

```bash
# Navigate to project directory
cd sevasetu-healthcare-ai

# Install dependencies
npm install

# Verify installation
npm list
```

### 2. Build TypeScript Code

```bash
npm run build
```

This compiles TypeScript files to JavaScript in the `dist/` directory.

## CDK Bootstrap

**Note**: This step is only required once per AWS account and region.

```bash
cdk bootstrap aws://ACCOUNT-ID/ap-south-1
```

Replace `ACCOUNT-ID` with your AWS account ID. You can find it with:
```bash
aws sts get-caller-identity --query Account --output text
```

## Deployment

### Development Environment

```bash
# Synthesize CloudFormation template (optional, for review)
cdk synth --context environment=dev

# Deploy to AWS
cdk deploy --context environment=dev

# Confirm deployment when prompted
# Type 'y' and press Enter
```

### Staging Environment

```bash
cdk deploy --context environment=staging
```

### Production Environment

```bash
# Production deployment with additional confirmation
cdk deploy --context environment=prod --require-approval broadening
```

## Post-Deployment Verification

### 1. Verify Stack Creation

```bash
aws cloudformation describe-stacks \
  --stack-name SevasetuDocumentIngestionStack-dev \
  --query 'Stacks[0].StackStatus'
```

Expected output: `"CREATE_COMPLETE"` or `"UPDATE_COMPLETE"`

### 2. Get Stack Outputs

```bash
aws cloudformation describe-stacks \
  --stack-name SevasetuDocumentIngestionStack-dev \
  --query 'Stacks[0].Outputs'
```

Save these outputs for later use:
- `DocumentBucketName`: S3 bucket name
- `EventBusName`: EventBridge event bus name
- `UploadHandlerArn`: Lambda function ARN
- `EncryptionKeyId`: KMS key ID

### 3. Test Document Upload

Set environment variable with bucket name:
```bash
export DOCUMENT_BUCKET_NAME=$(aws cloudformation describe-stacks \
  --stack-name SevasetuDocumentIngestionStack-dev \
  --query 'Stacks[0].Outputs[?OutputKey==`DocumentBucketName`].OutputValue' \
  --output text)
```

Create a test image file:
```bash
# Create a simple test image (requires ImageMagick)
convert -size 800x600 xc:white -pointsize 40 -draw "text 100,300 'Test Prescription'" test-prescription.jpg
```

Upload using the test script:
```bash
npx ts-node scripts/upload-test-document.ts \
  test-prescription.jpg \
  ABHA-1234567890 \
  prescription \
  asha-worker-test-001
```

### 4. Verify Lambda Execution

Check Lambda logs:
```bash
aws logs tail /aws/lambda/sevasetu-document-upload-dev --follow
```

You should see log entries indicating:
- Document validation
- Metadata extraction
- EventBridge event publishing

### 5. Verify EventBridge Event

List recent events:
```bash
aws events list-archives \
  --event-source-arn $(aws cloudformation describe-stacks \
    --stack-name SevasetuDocumentIngestionStack-dev \
    --query 'Stacks[0].Outputs[?OutputKey==`EventBusArn`].OutputValue' \
    --output text)
```

## Monitoring

### CloudWatch Dashboards

Create a custom dashboard to monitor key metrics:

```bash
aws cloudwatch put-dashboard \
  --dashboard-name SevaSetu-DocumentIngestion-dev \
  --dashboard-body file://monitoring/dashboard.json
```

### Key Metrics to Monitor

1. **Lambda Metrics**:
   - Invocations
   - Errors
   - Duration
   - Throttles

2. **S3 Metrics**:
   - NumberOfObjects
   - BucketSizeBytes
   - AllRequests
   - 4xxErrors
   - 5xxErrors

3. **EventBridge Metrics**:
   - Invocations
   - FailedInvocations
   - TriggeredRules

### CloudWatch Alarms

Set up alarms for critical issues:

```bash
# Lambda error alarm
aws cloudwatch put-metric-alarm \
  --alarm-name sevasetu-upload-handler-errors-dev \
  --alarm-description "Alert on Lambda errors" \
  --metric-name Errors \
  --namespace AWS/Lambda \
  --statistic Sum \
  --period 300 \
  --evaluation-periods 1 \
  --threshold 5 \
  --comparison-operator GreaterThanThreshold \
  --dimensions Name=FunctionName,Value=sevasetu-document-upload-dev
```

## Troubleshooting

### Common Issues

#### 1. CDK Bootstrap Error

**Error**: `This stack uses assets, so the toolkit stack must be deployed`

**Solution**:
```bash
cdk bootstrap aws://ACCOUNT-ID/REGION
```

#### 2. Permission Denied

**Error**: `User is not authorized to perform: cloudformation:CreateStack`

**Solution**: Ensure your IAM user/role has the required permissions listed in Prerequisites.

#### 3. Lambda Timeout

**Error**: Lambda function times out during execution

**Solution**: 
- Check CloudWatch logs for the specific error
- Verify S3 bucket permissions
- Ensure KMS key permissions are correct

#### 4. EventBridge Event Not Published

**Error**: No events appearing in EventBridge

**Solution**:
- Verify Lambda has `events:PutEvents` permission
- Check Lambda logs for EventBridge errors
- Verify event bus name in Lambda environment variables

### Debug Mode

Enable verbose logging:

```bash
# Set environment variable for Lambda
aws lambda update-function-configuration \
  --function-name sevasetu-document-upload-dev \
  --environment Variables={EVENT_BUS_NAME=sevasetu-event-bus-dev,ENVIRONMENT=dev,LOG_LEVEL=DEBUG}
```

## Rollback

### Rollback to Previous Version

If deployment fails or causes issues:

```bash
# List stack events to identify the issue
aws cloudformation describe-stack-events \
  --stack-name SevasetuDocumentIngestionStack-dev \
  --max-items 20

# Rollback (CDK doesn't support automatic rollback, so redeploy previous version)
git checkout <previous-commit>
npm run build
cdk deploy --context environment=dev
```

### Complete Stack Deletion

**Warning**: This will delete all resources including S3 bucket contents (in dev/staging).

```bash
cdk destroy --context environment=dev
```

For production, S3 bucket and KMS key are retained by default. Manual deletion required:

```bash
# Empty S3 bucket first
aws s3 rm s3://BUCKET-NAME --recursive

# Delete bucket
aws s3 rb s3://BUCKET-NAME

# Schedule KMS key deletion (7-30 days)
aws kms schedule-key-deletion --key-id KEY-ID --pending-window-in-days 30
```

## Security Best Practices

### 1. Rotate KMS Keys

Enable automatic key rotation:
```bash
aws kms enable-key-rotation --key-id KEY-ID
```

### 2. Enable S3 Access Logging

Access logs are automatically enabled and stored in `access-logs/` prefix.

### 3. Review IAM Policies

Regularly audit IAM roles and policies:
```bash
aws iam get-role-policy \
  --role-name SevasetuDocumentIngestionStack-dev-DocumentUploadHandlerServiceRole \
  --policy-name default
```

### 4. Enable AWS CloudTrail

Ensure CloudTrail is enabled for audit logging:
```bash
aws cloudtrail describe-trails
```

## Cost Optimization

### Estimated Monthly Costs (Development)

- **S3 Storage**: $0.023 per GB (first 50 TB)
- **Lambda**: $0.20 per 1M requests + $0.0000166667 per GB-second
- **KMS**: $1 per month per key + $0.03 per 10,000 requests
- **EventBridge**: $1.00 per million events
- **CloudWatch Logs**: $0.50 per GB ingested

**Example**: 1000 documents/month, 2MB average size
- S3: ~$0.05
- Lambda: ~$0.20
- KMS: ~$1.03
- EventBridge: ~$0.001
- CloudWatch: ~$0.10
- **Total**: ~$1.40/month

### Cost Reduction Tips

1. **Enable S3 Intelligent Tiering**: Automatically moves objects to cheaper storage classes
2. **Set CloudWatch Log Retention**: Reduce log retention period
3. **Use Reserved Capacity**: For production workloads with predictable traffic
4. **Monitor and Alert**: Set up billing alarms

## Next Steps

After successful deployment:

1. **Integrate with ASHA Dashboard**: Connect the upload API to the mobile dashboard
2. **Implement Lipi-Scan Scribe**: Deploy the OCR processing MCP server
3. **Add Property-Based Tests**: Implement encryption compliance tests (Task 2.2)
4. **Set Up CI/CD**: Automate deployment with GitHub Actions or AWS CodePipeline

## Support

For issues or questions:
- Check CloudWatch Logs for detailed error messages
- Review AWS CloudFormation events for deployment issues
- Consult the main README.md for architecture details
