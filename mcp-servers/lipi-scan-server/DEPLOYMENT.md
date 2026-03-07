# Lipi-Scan Scribe MCP Server - Deployment Guide

## Overview

This guide covers deploying the Lipi-Scan Scribe MCP server for the SevaSetu Healthcare AI system.

## Prerequisites

### AWS Requirements
- AWS Account with appropriate permissions
- Amazon Textract access enabled
- S3 bucket for document storage
- IAM role/user with the following permissions:
  - `textract:DetectDocumentText`
  - `textract:AnalyzeDocument`
  - `s3:GetObject`
  - `s3:ListBucket`

### Infrastructure Requirements
- Docker (for containerized deployment)
- Python 3.11+ (for local development)
- ARM64 compatible infrastructure (recommended for production)

## Local Development Setup

### 1. Clone and Setup

```bash
cd mcp-servers/lipi-scan-server

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure AWS Credentials

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your AWS credentials
# AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID>
# AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY>
# AWS_REGION=us-east-1
```

### 3. Run Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest --cov=src tests/

# Run specific test file
pytest tests/test_textract_service.py -v
```

### 4. Run Server Locally

```bash
# Run the MCP server
python -m src.server
```

## Docker Deployment

### 1. Build Docker Image

```bash
# Build for ARM64 (recommended for AWS Graviton)
docker build --platform linux/arm64 -t lipi-scan-server:latest .

# Build for AMD64 (x86_64)
docker build --platform linux/amd64 -t lipi-scan-server:latest .
```

### 2. Run with Docker Compose

```bash
# Start the server
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the server
docker-compose down
```

### 3. Run with Docker CLI

```bash
docker run -d \
  --name lipi-scan-server \
  -p 8000:8000 \
  -e AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID> \
  -e AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY> \
  -e AWS_REGION=us-east-1 \
  lipi-scan-server:latest
```

## AWS ECS Deployment

### 1. Push to Amazon ECR

```bash
# Authenticate Docker to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  <account-id>.dkr.ecr.us-east-1.amazonaws.com

# Create ECR repository
aws ecr create-repository \
  --repository-name sevasetu/lipi-scan-server \
  --region us-east-1

# Tag image
docker tag lipi-scan-server:latest \
  <account-id>.dkr.ecr.us-east-1.amazonaws.com/sevasetu/lipi-scan-server:latest

# Push image
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/sevasetu/lipi-scan-server:latest
```

### 2. Create ECS Task Definition

```json
{
  "family": "lipi-scan-server",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "runtimePlatform": {
    "cpuArchitecture": "ARM64",
    "operatingSystemFamily": "LINUX"
  },
  "containerDefinitions": [
    {
      "name": "lipi-scan-server",
      "image": "<account-id>.dkr.ecr.us-east-1.amazonaws.com/sevasetu/lipi-scan-server:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "AWS_REGION",
          "value": "us-east-1"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/lipi-scan-server",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ],
  "executionRoleArn": "arn:aws:iam::<account-id>:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::<account-id>:role/lipi-scan-server-task-role"
}
```

### 3. Create IAM Task Role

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
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::sevasetu-documents",
        "arn:aws:s3:::sevasetu-documents/*"
      ]
    }
  ]
}
```

### 4. Create ECS Service

```bash
aws ecs create-service \
  --cluster sevasetu-cluster \
  --service-name lipi-scan-server \
  --task-definition lipi-scan-server:1 \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}"
```

## AWS CDK Deployment

The infrastructure is defined in the main SevaSetu CDK stack. To deploy:

```bash
# From project root
cd infrastructure

# Install dependencies
npm install

# Deploy the stack
cdk deploy SevaSetu-LipiScanServer-Stack
```

## Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `AWS_REGION` | AWS region for services | `us-east-1` | Yes |
| `AWS_ACCESS_KEY_ID` | AWS access key | - | Yes (if not using IAM role) |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key | - | Yes (if not using IAM role) |
| `MCP_SERVER_PORT` | Server port | `8000` | No |
| `TEXTRACT_MIN_CONFIDENCE` | Minimum confidence threshold | `0.70` | No |
| `LOG_LEVEL` | Logging level | `INFO` | No |

### AWS IAM Permissions

Minimum required permissions for the MCP server:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "textract:DetectDocumentText"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject"
      ],
      "Resource": "arn:aws:s3:::sevasetu-documents/*"
    }
  ]
}
```

## Monitoring and Logging

### CloudWatch Logs

Logs are automatically sent to CloudWatch Logs when running on ECS:

```bash
# View logs
aws logs tail /ecs/lipi-scan-server --follow
```

### Health Checks

The container includes a basic health check. For production, implement a proper health endpoint:

```python
# Add to server.py
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "lipi-scan-server"}
```

### Metrics

Monitor these key metrics:
- OCR processing time (target: <30 seconds)
- Confidence scores (target: >95%)
- Error rates
- API latency

## Scaling

### Horizontal Scaling

```bash
# Update ECS service desired count
aws ecs update-service \
  --cluster sevasetu-cluster \
  --service lipi-scan-server \
  --desired-count 5
```

### Auto Scaling

Configure ECS auto-scaling based on:
- CPU utilization (target: 70%)
- Memory utilization (target: 80%)
- Custom metric: OCR queue depth

## Troubleshooting

### Common Issues

1. **Textract API Errors**
   - Check IAM permissions
   - Verify AWS region configuration
   - Ensure S3 bucket access

2. **Low Confidence Scores**
   - Check document image quality
   - Verify document format (JPEG, PNG, PDF)
   - Review Textract response for warnings

3. **Container Startup Failures**
   - Check CloudWatch logs
   - Verify environment variables
   - Ensure ECR image is accessible

### Debug Mode

Enable debug logging:

```bash
docker run -e LOG_LEVEL=DEBUG lipi-scan-server:latest
```

## Security Best Practices

1. **Use IAM Roles**: Prefer IAM roles over access keys in production
2. **Encrypt at Rest**: Enable S3 bucket encryption with KMS
3. **Network Security**: Use VPC endpoints for AWS services
4. **Secrets Management**: Use AWS Secrets Manager for sensitive data
5. **Least Privilege**: Grant minimum required IAM permissions

## Performance Optimization

1. **Use ARM64**: Deploy on AWS Graviton for better price/performance
2. **Batch Processing**: Process multiple documents in parallel
3. **Caching**: Cache frequently accessed reference data
4. **Connection Pooling**: Reuse AWS SDK connections

## Next Steps

After deploying the MCP server:

1. Integrate with Amazon Bedrock Agents (Task 3.3)
2. Add Amazon Comprehend Medical for entity extraction (Task 3.3)
3. Implement medical code mapping (Task 3.5)
4. Set up monitoring and alerting
5. Configure auto-scaling policies

## Support

For issues or questions:
- Check CloudWatch logs
- Review test results: `pytest tests/ -v`
- Consult the main SevaSetu documentation
