# Quick AWS Setup - 5 Minute Guide

## Prerequisites Check
```bash
# Check AWS CLI
aws --version

# Check credentials
aws sts get-caller-identity

# Check Node.js
node --version

# Check Python
python --version
```

## Option 1: Automated Setup (Recommended)

### Windows
```bash
setup-aws-integration.bat
```

### Linux/Mac
```bash
chmod +x setup-aws-integration.sh
./setup-aws-integration.sh
```

## Option 2: Manual Setup (5 Steps)

### Step 1: Enable Bedrock Models (2 minutes)
1. Go to https://console.aws.amazon.com/bedrock/
2. Click "Model access"
3. Enable:
   - Anthropic Claude 3 Sonnet
   - Amazon Titan Embeddings

### Step 2: Deploy Infrastructure (20 minutes)
```bash
cd infrastructure
npm install
cdk bootstrap
cdk deploy SevasetuDocumentIngestionStack-dev --require-approval never
cdk deploy SevasetuOpenSearchStack-dev --require-approval never
```

### Step 3: Get OpenSearch Endpoint (30 seconds)
```bash
aws cloudformation describe-stacks \
  --stack-name SevasetuOpenSearchStack-dev \
  --query "Stacks[0].Outputs[?OutputKey=='OpenSearchDomainEndpoint'].OutputValue" \
  --output text
```

Copy the endpoint URL.

### Step 4: Update Configuration (1 minute)

Edit these files and set `MOCK_MODE=false`:
- `mcp-servers/lipi-scan-server/.env`
- `mcp-servers/sanskriti-liaison-server/.env`
- `mcp-servers/sarthi-registry-server/.env`

In `mcp-servers/sarthi-registry-server/.env`, also update:
```bash
OPENSEARCH_ENDPOINT=<YOUR_OPENSEARCH_ENDPOINT>
```

### Step 5: Load Data & Test (2 minutes)
```bash
cd mcp-servers/sarthi-registry-server
python scripts/load_sample_data.py
```

## Verify Setup

```bash
# Start servers
./start-servers.bat  # Windows
./start-servers.sh   # Linux/Mac

# Start dashboard
cd dashboard
npm run dev
```

Open http://localhost:5173 and upload a test document.

## Troubleshooting

### "AccessDeniedException"
→ Check IAM permissions for the service

### "ModelNotAvailableException"
→ Enable model in Bedrock console

### "Connection timeout" to OpenSearch
→ Wait 15-20 minutes for OpenSearch to deploy

### Tests failing
→ Verify `MOCK_MODE=false` in all `.env` files

## Cost Alert

Development environment costs ~$30/month. Set up billing alerts:

```bash
aws budgets create-budget \
  --account-id YOUR_ACCOUNT_ID \
  --budget file://budget.json
```

## Quick Commands

```bash
# Check stack status
aws cloudformation describe-stacks --stack-name SevasetuOpenSearchStack-dev

# View logs
aws logs tail /aws/lambda/sevasetu-document-upload-dev --follow

# Delete everything (careful!)
cdk destroy --all
```

## Next Steps

1. ✅ Review [AWS_INTEGRATION_GUIDE.md](./AWS_INTEGRATION_GUIDE.md)
2. ✅ Set up monitoring
3. ✅ Configure alerts
4. ✅ Load production data

## Support

- 📖 Full Guide: [AWS_INTEGRATION_GUIDE.md](./AWS_INTEGRATION_GUIDE.md)
- 📖 Summary: [AWS_INTEGRATION_SUMMARY.md](./AWS_INTEGRATION_SUMMARY.md)
- 🆘 Issues: Check CloudWatch Logs
