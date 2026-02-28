# Deployment Guide: Scheme Sarthi MCP Server

This guide covers deploying the Scheme Sarthi MCP server for PM-JAY benefit registry search.

## Prerequisites

### AWS Services Required

1. **Amazon OpenSearch Service**
   - Domain with k-NN plugin enabled
   - Index: `pmjay-benefits`
   - Vector dimension: 1536 (Amazon Titan Embeddings)

2. **Amazon Bedrock**
   - Access to `amazon.titan-embed-text-v1` model
   - Enabled in your AWS region

3. **AWS IAM Permissions**
   - OpenSearch: Read/Write access
   - Bedrock: InvokeModel permission
   - CloudWatch: Logs (optional)

### Local Development Requirements

- Python 3.11+
- Docker (for containerized deployment)
- AWS CLI configured with credentials

## Setup Amazon OpenSearch

### 1. Create OpenSearch Domain

```bash
aws opensearch create-domain \
  --domain-name sevasetu-pmjay-registry \
  --engine-version OpenSearch_2.11 \
  --cluster-config InstanceType=t3.small.search,InstanceCount=1 \
  --ebs-options EBSEnabled=true,VolumeType=gp3,VolumeSize=20 \
  --access-policies '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"AWS": "*"},
      "Action": "es:*",
      "Resource": "arn:aws:es:us-east-1:ACCOUNT_ID:domain/sevasetu-pmjay-registry/*"
    }]
  }'
```

### 2. Enable k-NN Plugin

The k-NN plugin is enabled by default in OpenSearch 2.x. Verify with:

```bash
curl -XGET "https://YOUR-OPENSEARCH-ENDPOINT/_cat/plugins?v"
```

### 3. Create Index with Vector Mappings

The server automatically creates the index on first run, or you can create it manually:

```python
from src.opensearch_service import OpenSearchService

service = OpenSearchService()
await service.ensure_index_exists()
```

## Local Development Setup

### 1. Install Dependencies

```bash
cd mcp-servers/sarthi-registry-server
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your AWS credentials and OpenSearch endpoint
```

### 3. Run the Server

```bash
python -m src.server
```

The server will start and listen for MCP protocol messages on stdin/stdout.

## Docker Deployment

### 1. Build Docker Image

```bash
docker build --platform linux/arm64 -t sarthi-registry-server:latest .
```

### 2. Run with Docker Compose

```bash
# Set environment variables in .env file
docker-compose up -d
```

### 3. Verify Deployment

```bash
docker logs sarthi-registry-server
```

## AWS ECS Deployment

### 1. Push Image to ECR

```bash
# Create ECR repository
aws ecr create-repository --repository-name sarthi-registry-server

# Login to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com

# Tag and push image
docker tag sarthi-registry-server:latest \
  ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/sarthi-registry-server:latest

docker push ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/sarthi-registry-server:latest
```

### 2. Create ECS Task Definition

```json
{
  "family": "sarthi-registry-server",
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
      "name": "sarthi-registry-server",
      "image": "ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/sarthi-registry-server:latest",
      "essential": true,
      "environment": [
        {"name": "AWS_REGION", "value": "us-east-1"},
        {"name": "OPENSEARCH_INDEX", "value": "pmjay-benefits"}
      ],
      "secrets": [
        {"name": "OPENSEARCH_ENDPOINT", "valueFrom": "arn:aws:secretsmanager:..."}
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/sarthi-registry-server",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

### 3. Create ECS Service

```bash
aws ecs create-service \
  --cluster sevasetu-cluster \
  --service-name sarthi-registry-server \
  --task-definition sarthi-registry-server \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx]}"
```

## Loading PM-JAY Registry Data

### 1. Prepare Benefit Data

Create a JSON file with PM-JAY benefits:

```json
{
  "package_code": "CABG001",
  "package_name": "Coronary Artery Bypass Grafting",
  "procedure_code": "CABG001",
  "procedure_name": "CABG",
  "package_rate": 150000,
  "pre_auth_required": true,
  "follow_up_days": 30,
  "hospital_tier": "tertiary",
  "specialty": "Cardiology",
  "eligibility_criteria": ["PM-JAY enrolled", "Age 18+"],
  "icd10_mapping": ["I25.1", "I25.5"],
  "snomed_mapping": ["414024009"],
  "restrictions": {
    "age_limit": {"min": 18, "max": 80}
  }
}
```

### 2. Index Benefits

```python
from src.opensearch_service import OpenSearchService
from src.models import Benefit
import json

service = OpenSearchService()

# Load benefits from file
with open('pmjay_benefits.json', 'r') as f:
    benefits_data = json.load(f)

# Index each benefit
for benefit_data in benefits_data:
    benefit = Benefit(**benefit_data)
    await service.index_benefit(benefit)
```

### 3. Verify Data

```bash
curl -XGET "https://YOUR-OPENSEARCH-ENDPOINT/pmjay-benefits/_count"
```

## Monitoring and Maintenance

### CloudWatch Logs

Monitor server logs in CloudWatch:

```bash
aws logs tail /ecs/sarthi-registry-server --follow
```

### Performance Metrics

Key metrics to monitor:
- Query latency (target: <5 seconds)
- Vector search performance
- OpenSearch cluster health
- Bedrock API calls and latency

### Data Sync

Set up periodic sync with NHA registry:

```bash
# Create EventBridge rule for daily sync
aws events put-rule \
  --name pmjay-registry-sync \
  --schedule-expression "cron(0 2 * * ? *)"
```

## Troubleshooting

### OpenSearch Connection Issues

```bash
# Test connectivity
curl -XGET "https://YOUR-OPENSEARCH-ENDPOINT/_cluster/health"

# Check IAM permissions
aws iam get-role-policy --role-name ECSTaskRole --policy-name OpenSearchAccess
```

### Bedrock Access Issues

```bash
# Verify Bedrock model access
aws bedrock list-foundation-models --region us-east-1

# Test embedding generation
aws bedrock-runtime invoke-model \
  --model-id amazon.titan-embed-text-v1 \
  --body '{"inputText":"test"}' \
  output.json
```

### Vector Search Not Working

1. Verify k-NN plugin is enabled
2. Check index mappings include `procedure_embedding` field
3. Ensure embeddings are 1536 dimensions
4. Verify `knn: true` in index settings

## Security Considerations

1. **Network Security**
   - Use VPC endpoints for OpenSearch
   - Restrict security group access
   - Enable encryption in transit

2. **Data Security**
   - Enable encryption at rest for OpenSearch
   - Use AWS Secrets Manager for credentials
   - Implement least-privilege IAM policies

3. **API Security**
   - Implement rate limiting
   - Add request validation
   - Monitor for anomalous access patterns

## Cost Optimization

1. **OpenSearch**
   - Use t3.small instances for development
   - Enable UltraWarm for cold data
   - Set up index lifecycle policies

2. **Bedrock**
   - Cache embeddings when possible
   - Batch embedding requests
   - Monitor token usage

3. **ECS**
   - Use Fargate Spot for non-critical workloads
   - Right-size task resources
   - Enable auto-scaling based on demand

## Next Steps

1. Set up CI/CD pipeline for automated deployments
2. Implement comprehensive monitoring and alerting
3. Configure auto-scaling policies
4. Set up disaster recovery procedures
5. Implement A/B testing for search improvements
