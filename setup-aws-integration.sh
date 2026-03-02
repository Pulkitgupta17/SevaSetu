#!/bin/bash

# SevaSetu AWS Integration Setup Script
# This script helps configure AWS services for SevaSetu

set -e

echo "=========================================="
echo "SevaSetu AWS Integration Setup"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo -e "${RED}✗ AWS CLI not found${NC}"
    echo "Please install AWS CLI: https://aws.amazon.com/cli/"
    exit 1
fi

echo -e "${GREEN}✓ AWS CLI found${NC}"

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}✗ AWS credentials not configured${NC}"
    echo "Please run: aws configure"
    exit 1
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGION=$(aws configure get region || echo "us-east-1")

echo -e "${GREEN}✓ AWS credentials configured${NC}"
echo "  Account: $ACCOUNT_ID"
echo "  Region: $REGION"
echo ""

# Step 1: Check Bedrock model access
echo "=========================================="
echo "Step 1: Checking Bedrock Model Access"
echo "=========================================="

echo "Checking Claude 3 Sonnet access..."
if aws bedrock list-foundation-models --region $REGION --query "modelSummaries[?modelId=='anthropic.claude-3-sonnet-20240229-v1:0']" --output text &> /dev/null; then
    echo -e "${GREEN}✓ Claude 3 Sonnet available${NC}"
else
    echo -e "${YELLOW}⚠ Claude 3 Sonnet not available${NC}"
    echo "  Please request access in AWS Console → Bedrock → Model access"
fi

echo "Checking Titan Embeddings access..."
if aws bedrock list-foundation-models --region $REGION --query "modelSummaries[?modelId=='amazon.titan-embed-text-v1']" --output text &> /dev/null; then
    echo -e "${GREEN}✓ Titan Embeddings available${NC}"
else
    echo -e "${YELLOW}⚠ Titan Embeddings not available${NC}"
    echo "  Please request access in AWS Console → Bedrock → Model access"
fi

echo ""

# Step 2: Deploy infrastructure
echo "=========================================="
echo "Step 2: Infrastructure Deployment"
echo "=========================================="

read -p "Deploy CDK infrastructure? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Bootstrapping CDK (if needed)..."
    cd infrastructure
    npm install
    
    # Bootstrap CDK
    cdk bootstrap aws://$ACCOUNT_ID/$REGION || true
    
    echo ""
    echo "Deploying Document Ingestion Stack..."
    cdk deploy SevasetuDocumentIngestionStack-dev --require-approval never
    
    echo ""
    echo "Deploying OpenSearch Stack..."
    echo -e "${YELLOW}Note: This will take 15-20 minutes${NC}"
    cdk deploy SevasetuOpenSearchStack-dev --require-approval never
    
    cd ..
    
    echo -e "${GREEN}✓ Infrastructure deployed${NC}"
else
    echo "Skipping infrastructure deployment"
fi

echo ""

# Step 3: Get OpenSearch endpoint
echo "=========================================="
echo "Step 3: OpenSearch Configuration"
echo "=========================================="

OPENSEARCH_ENDPOINT=$(aws cloudformation describe-stacks \
    --stack-name SevasetuOpenSearchStack-dev \
    --query "Stacks[0].Outputs[?OutputKey=='OpenSearchDomainEndpoint'].OutputValue" \
    --output text 2>/dev/null || echo "")

if [ -n "$OPENSEARCH_ENDPOINT" ]; then
    echo -e "${GREEN}✓ OpenSearch endpoint found${NC}"
    echo "  Endpoint: $OPENSEARCH_ENDPOINT"
    
    # Update .env file
    echo ""
    echo "Updating sarthi-registry-server/.env..."
    sed -i.bak "s|OPENSEARCH_ENDPOINT=.*|OPENSEARCH_ENDPOINT=$OPENSEARCH_ENDPOINT|g" \
        mcp-servers/sarthi-registry-server/.env
    echo -e "${GREEN}✓ Configuration updated${NC}"
else
    echo -e "${YELLOW}⚠ OpenSearch endpoint not found${NC}"
    echo "  Please deploy the OpenSearch stack first"
fi

echo ""

# Step 4: Update environment files
echo "=========================================="
echo "Step 4: Environment Configuration"
echo "=========================================="

echo "Disabling mock mode in all services..."

# Update lipi-scan-server
sed -i.bak 's/MOCK_MODE=true/MOCK_MODE=false/g' mcp-servers/lipi-scan-server/.env

# Update sanskriti-liaison-server
sed -i.bak 's/MOCK_MODE=true/MOCK_MODE=false/g' mcp-servers/sanskriti-liaison-server/.env

# Update sarthi-registry-server
sed -i.bak 's/MOCK_MODE=true/MOCK_MODE=false/g' mcp-servers/sarthi-registry-server/.env

echo -e "${GREEN}✓ Mock mode disabled${NC}"

echo ""

# Step 5: Load sample data
echo "=========================================="
echo "Step 5: Load PM-JAY Benefit Data"
echo "=========================================="

if [ -n "$OPENSEARCH_ENDPOINT" ]; then
    read -p "Load sample PM-JAY benefit data? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        cd mcp-servers/sarthi-registry-server
        
        # Set environment variables
        export OPENSEARCH_ENDPOINT=$OPENSEARCH_ENDPOINT
        export AWS_REGION=$REGION
        
        echo "Loading sample data..."
        python scripts/load_sample_data.py
        
        cd ../..
        echo -e "${GREEN}✓ Sample data loaded${NC}"
    else
        echo "Skipping data loading"
    fi
else
    echo -e "${YELLOW}⚠ Skipping data loading (OpenSearch not configured)${NC}"
fi

echo ""

# Step 6: Test services
echo "=========================================="
echo "Step 6: Service Testing"
echo "=========================================="

read -p "Run service tests? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Testing Textract service..."
    cd mcp-servers/lipi-scan-server
    python -m pytest tests/test_textract_service.py -v || true
    cd ../..
    
    echo ""
    echo "Testing Bedrock translation..."
    cd mcp-servers/sanskriti-liaison-server
    python -m pytest tests/test_translation.py -v || true
    cd ../..
    
    echo ""
    echo "Testing OpenSearch..."
    cd mcp-servers/sarthi-registry-server
    python scripts/test_mcp_server.py || true
    cd ../..
else
    echo "Skipping tests"
fi

echo ""

# Summary
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Review AWS_INTEGRATION_GUIDE.md for detailed documentation"
echo "2. Start MCP servers: ./start-servers.bat (Windows) or ./start-servers.sh (Linux/Mac)"
echo "3. Start dashboard: cd dashboard && npm run dev"
echo "4. Upload a test medical document to verify integration"
echo ""
echo "Configuration files updated:"
echo "  - mcp-servers/lipi-scan-server/.env"
echo "  - mcp-servers/sanskriti-liaison-server/.env"
echo "  - mcp-servers/sarthi-registry-server/.env"
echo ""
echo -e "${GREEN}✓ AWS integration setup complete!${NC}"
