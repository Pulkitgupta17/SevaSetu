# AWS Integration Troubleshooting Guide

Common issues and solutions when integrating SevaSetu with AWS services.

## Table of Contents

1. [AWS Credentials Issues](#aws-credentials-issues)
2. [Textract Errors](#textract-errors)
3. [Comprehend Medical Errors](#comprehend-medical-errors)
4. [Bedrock Errors](#bedrock-errors)
5. [Polly Errors](#polly-errors)
6. [OpenSearch Errors](#opensearch-errors)
7. [Infrastructure Deployment Issues](#infrastructure-deployment-issues)
8. [Performance Issues](#performance-issues)
9. [Cost Issues](#cost-issues)

---

## AWS Credentials Issues

### Error: "Unable to locate credentials"

**Symptoms**:
```
botocore.exceptions.NoCredentialsError: Unable to locate credentials
```

**Solutions**:

1. **Check AWS CLI configuration**:
```bash
aws configure list
```

2. **Set credentials in environment**:
```bash
export AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID>
export AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY>
export AWS_REGION=us-east-1
```

3. **Verify credentials work**:
```bash
aws sts get-caller-identity
```

4. **Check .env files**:
Ensure all `.env` files have correct credentials:
```bash
AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID>
AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY>
AWS_REGION=us-east-1
```

### Error: "The security token included in the request is invalid"

**Cause**: Expired or invalid credentials

**Solutions**:

1. **Refresh credentials**:
```bash
aws configure
```

2. **If using temporary credentials**, refresh session token:
```bash
aws sts get-session-token
```

3. **Check IAM user status** in AWS Console

---

## Textract Errors

### Error: "AccessDeniedException"

**Symptoms**:
```
botocore.exceptions.ClientError: An error occurred (AccessDeniedException) when calling the DetectDocumentText operation
```

**Solutions**:

1. **Add Textract permissions to IAM user/role**:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "textract:DetectDocumentText",
        "textract:AnalyzeDocument",
        "textract:GetDocumentAnalysis"
      ],
      "Resource": "*"
    }
  ]
}
```

2. **Verify service is available in your region**:
```bash
aws textract help
```

### Error: "ProvisionedThroughputExceededException"

**Symptoms**:
```
Rate exceeded for operation DetectDocumentText
```

**Solutions**:

1. **Implement exponential backoff** (already in code):
```python
import time
from botocore.exceptions import ClientError

max_retries = 3
for attempt in range(max_retries):
    try:
        response = textract_client.detect_document_text(...)
        break
    except ClientError as e:
        if e.response['Error']['Code'] == 'ProvisionedThroughputExceededException':
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # Exponential backoff
            else:
                raise
```

2. **Request quota increase** in AWS Service Quotas console

### Error: "InvalidParameterException: Document too large"

**Cause**: Document exceeds 10MB limit

**Solutions**:

1. **Compress images** before upload
2. **Use S3-based processing** for large documents
3. **Split multi-page PDFs** into smaller chunks

---

## Comprehend Medical Errors

### Error: "TextSizeLimitExceededException"

**Symptoms**:
```
Text size exceeds the limit of 20000 bytes
```

**Solutions**:

1. **Split text into chunks**:
```python
def chunk_text(text, max_bytes=20000):
    chunks = []
    current_chunk = ""
    
    for sentence in text.split('.'):
        if len(current_chunk.encode('utf-8')) + len(sentence.encode('utf-8')) < max_bytes:
            current_chunk += sentence + '.'
        else:
            chunks.append(current_chunk)
            current_chunk = sentence + '.'
    
    if current_chunk:
        chunks.append(current_chunk)
    
    return chunks
```

2. **Process chunks separately** and merge results

### Error: "ThrottlingException"

**Solutions**:

1. **Implement rate limiting**:
```python
import time
from functools import wraps

def rate_limit(calls_per_second=1):
    min_interval = 1.0 / calls_per_second
    last_called = [0.0]
    
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            elapsed = time.time() - last_called[0]
            left_to_wait = min_interval - elapsed
            if left_to_wait > 0:
                time.sleep(left_to_wait)
            ret = func(*args, **kwargs)
            last_called[0] = time.time()
            return ret
        return wrapper
    return decorator
```

2. **Request quota increase**

---

## Bedrock Errors

### Error: "ModelNotAvailableException"

**Symptoms**:
```
The requested model is not available in your account
```

**Solutions**:

1. **Request model access**:
   - Go to AWS Console → Bedrock
   - Click "Model access"
   - Request access to Claude 3 Sonnet
   - Wait for approval (usually instant)

2. **Verify model ID is correct**:
```python
BEDROCK_MODEL_ID = "anthropic.claude-3-sonnet-20240229-v1:0"
```

3. **Check region availability**:
```bash
aws bedrock list-foundation-models --region us-east-1
```

### Error: "ThrottlingException"

**Symptoms**:
```
Rate exceeded for model invocations
```

**Solutions**:

1. **Implement token bucket algorithm**:
```python
import time
from collections import deque

class TokenBucket:
    def __init__(self, rate, capacity):
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last_update = time.time()
    
    def consume(self, tokens=1):
        now = time.time()
        elapsed = now - self.last_update
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
        self.last_update = now
        
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False
```

2. **Request quota increase** for Bedrock

### Error: "ValidationException: Input is too long"

**Cause**: Prompt exceeds model's context window

**Solutions**:

1. **Reduce prompt size**
2. **Summarize input text** before sending
3. **Use Claude 3 Opus** for larger context (100K tokens)

---

## Polly Errors

### Error: "InvalidSsmlException"

**Symptoms**:
```
The SSML you provided is invalid
```

**Solutions**:

1. **Validate SSML syntax**:
```python
import xml.etree.ElementTree as ET

def validate_ssml(ssml_text):
    try:
        ET.fromstring(ssml_text)
        return True
    except ET.ParseError as e:
        print(f"Invalid SSML: {e}")
        return False
```

2. **Escape special characters**:
```python
import html

def escape_for_ssml(text):
    return html.escape(text)
```

### Error: "TextLengthExceededException"

**Cause**: Text exceeds 3000 characters for standard voices or 100,000 for neural voices

**Solutions**:

1. **Split text into chunks**:
```python
def chunk_text_for_polly(text, max_length=3000):
    sentences = text.split('.')
    chunks = []
    current_chunk = ""
    
    for sentence in sentences:
        if len(current_chunk) + len(sentence) < max_length:
            current_chunk += sentence + '.'
        else:
            chunks.append(current_chunk)
            current_chunk = sentence + '.'
    
    if current_chunk:
        chunks.append(current_chunk)
    
    return chunks
```

2. **Use neural voices** for longer text (100K limit)

---

## OpenSearch Errors

### Error: "Connection timeout"

**Symptoms**:
```
opensearchpy.exceptions.ConnectionTimeout: Connection timeout
```

**Solutions**:

1. **Check OpenSearch domain status**:
```bash
aws opensearch describe-domain --domain-name sevasetu-pmjay-dev
```

2. **Verify security group rules** allow your IP

3. **Check VPC configuration** if using VPC access

4. **Wait for domain to be active** (takes 15-20 minutes after creation)

### Error: "403 Forbidden"

**Symptoms**:
```
opensearchpy.exceptions.AuthorizationException: 403 Forbidden
```

**Solutions**:

1. **Update access policy**:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::ACCOUNT_ID:user/YOUR_USER"
      },
      "Action": "es:*",
      "Resource": "arn:aws:es:REGION:ACCOUNT_ID:domain/DOMAIN_NAME/*"
    }
  ]
}
```

2. **Check IAM credentials** are correct

3. **Verify AWS4Auth signature** is working:
```python
from requests_aws4auth import AWS4Auth
import boto3

credentials = boto3.Session().get_credentials()
awsauth = AWS4Auth(
    credentials.access_key,
    credentials.secret_key,
    'us-east-1',
    'es',
    session_token=credentials.token
)
```

### Error: "IndexNotFoundException"

**Cause**: Index doesn't exist

**Solutions**:

1. **Create index**:
```bash
cd mcp-servers/sarthi-registry-server
python scripts/load_sample_data.py
```

2. **Verify index exists**:
```python
from opensearchpy import OpenSearch

client = OpenSearch(...)
print(client.indices.exists(index='pmjay-benefits'))
```

---

## Infrastructure Deployment Issues

### Error: "Stack already exists"

**Solutions**:

1. **Update existing stack**:
```bash
cdk deploy --force
```

2. **Delete and recreate**:
```bash
cdk destroy
cdk deploy
```

### Error: "Insufficient permissions"

**Solutions**:

1. **Add CloudFormation permissions**:
```json
{
  "Effect": "Allow",
  "Action": [
    "cloudformation:*",
    "s3:*",
    "lambda:*",
    "iam:*",
    "kms:*",
    "logs:*",
    "events:*",
    "opensearch:*"
  ],
  "Resource": "*"
}
```

2. **Use admin role** for initial deployment

### Error: "Resource limit exceeded"

**Cause**: AWS service quota reached

**Solutions**:

1. **Check service quotas**:
```bash
aws service-quotas list-service-quotas --service-code opensearch
```

2. **Request quota increase** in AWS Console

---

## Performance Issues

### Slow Textract Processing

**Solutions**:

1. **Use async processing** for large documents:
```python
# Start async job
response = textract_client.start_document_text_detection(
    DocumentLocation={'S3Object': {'Bucket': bucket, 'Name': key}}
)
job_id = response['JobId']

# Poll for completion
while True:
    response = textract_client.get_document_text_detection(JobId=job_id)
    status = response['JobStatus']
    if status in ['SUCCEEDED', 'FAILED']:
        break
    time.sleep(5)
```

2. **Optimize image quality** (300 DPI recommended)

3. **Use parallel processing** for multiple documents

### Slow OpenSearch Queries

**Solutions**:

1. **Add caching**:
```python
from functools import lru_cache

@lru_cache(maxsize=100)
def search_benefits(icd10_code):
    return opensearch_service.search(...)
```

2. **Optimize index mappings**

3. **Use query profiling**:
```python
response = client.search(
    index='pmjay-benefits',
    body={'query': {...}, 'profile': True}
)
print(response['profile'])
```

---

## Cost Issues

### Unexpected High Costs

**Solutions**:

1. **Check Cost Explorer**:
```bash
aws ce get-cost-and-usage \
  --time-period Start=2024-01-01,End=2024-01-31 \
  --granularity MONTHLY \
  --metrics BlendedCost
```

2. **Set up billing alerts**:
```bash
aws budgets create-budget \
  --account-id ACCOUNT_ID \
  --budget file://budget.json
```

3. **Review service usage**:
   - Textract: Check page count
   - Bedrock: Check token usage
   - OpenSearch: Check instance size
   - S3: Check storage and requests

4. **Optimize costs**:
   - Use S3 Intelligent-Tiering
   - Set CloudWatch log retention to 7 days
   - Use Reserved Instances for OpenSearch
   - Enable S3 lifecycle policies

---

## Getting Help

### Check Logs

```bash
# Lambda logs
aws logs tail /aws/lambda/sevasetu-document-upload-dev --follow

# CloudWatch Insights query
aws logs start-query \
  --log-group-name /aws/lambda/sevasetu-document-upload-dev \
  --start-time $(date -d '1 hour ago' +%s) \
  --end-time $(date +%s) \
  --query-string 'fields @timestamp, @message | filter @message like /ERROR/'
```

### AWS Support

1. **Basic Support**: Community forums
2. **Developer Support**: $29/month, 12-24 hour response
3. **Business Support**: $100/month, 1-hour response for urgent issues

### Community Resources

- AWS Forums: https://forums.aws.amazon.com/
- Stack Overflow: Tag with `amazon-web-services`
- AWS re:Post: https://repost.aws/

### Emergency Rollback

If all else fails, rollback to mock mode:

```bash
# Set mock mode in all .env files
sed -i 's/MOCK_MODE=false/MOCK_MODE=true/g' mcp-servers/*/. env

# Restart servers
./start-servers.bat  # Windows
./start-servers.sh   # Linux/Mac
```

---

## Preventive Measures

1. **Enable CloudTrail** for audit logging
2. **Set up CloudWatch alarms** for errors
3. **Implement health checks** for all services
4. **Regular backups** of OpenSearch data
5. **Test disaster recovery** procedures
6. **Monitor service quotas** proactively
7. **Keep dependencies updated**
8. **Document all customizations**

---

## Additional Resources

- [AWS Textract Troubleshooting](https://docs.aws.amazon.com/textract/latest/dg/troubleshooting.html)
- [Comprehend Medical Troubleshooting](https://docs.aws.amazon.com/comprehend-medical/latest/dev/troubleshooting.html)
- [Bedrock Troubleshooting](https://docs.aws.amazon.com/bedrock/latest/userguide/troubleshooting.html)
- [OpenSearch Troubleshooting](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/handling-errors.html)
