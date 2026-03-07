# Starting SevaSetu - Complete Guide

## Prerequisites

### Software Requirements
- Python 3.10+
- Node.js 18+
- npm or yarn
- AWS CLI configured (for production)

### AWS Services (for production)
- Amazon Textract
- Amazon Comprehend Medical
- Amazon OpenSearch
- Amazon Bedrock
- Amazon Polly
- Amazon S3
- AWS KMS

## Local Development Setup

### Step 1: Install Dependencies

**MCP Servers (Python):**
```bash
# Lipi-Scan Scribe
cd mcp-servers/lipi-scan-server
pip install -r requirements.txt

# Scheme Sarthi
cd ../sarthi-registry-server
pip install -r requirements.txt

# Sanskriti Liaison
cd ../sanskriti-liaison-server
pip install -r requirements.txt
```

**FHIR Models (TypeScript):**
```bash
cd shared/fhir-models
npm install
npm run build
```

**Dashboard (React):**
```bash
cd dashboard
npm install
```

### Step 2: Configure Environment Variables

**Create `.env` files for each MCP server:**

`mcp-servers/lipi-scan-server/.env`:
```env
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID>
AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY>
```

`mcp-servers/sarthi-registry-server/.env`:
```env
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID>
AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY>
OPENSEARCH_ENDPOINT=<YOUR_OPENSEARCH_ENDPOINT>
OPENSEARCH_USERNAME=admin
OPENSEARCH_PASSWORD=<YOUR_OPENSEARCH_PASSWORD>
```

`mcp-servers/sanskriti-liaison-server/.env`:
```env
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID>
AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY>
```

`dashboard/.env`:
```env
VITE_API_BASE_URL=http://localhost:8000
```

### Step 3: Start All Services

**Option A: Manual Start (Recommended for Development)**

Open 4 terminal windows:

**Terminal 1 - Lipi-Scan Scribe:**
```bash
cd mcp-servers/lipi-scan-server
python -m src.server
```

**Terminal 2 - Scheme Sarthi:**
```bash
cd mcp-servers/sarthi-registry-server
python -m src.server
```

**Terminal 3 - Sanskriti Liaison:**
```bash
cd mcp-servers/sanskriti-liaison-server
python -m src.server
```

**Terminal 4 - Dashboard:**
```bash
cd dashboard
npm run dev
```

**Option B: Using Docker Compose (Coming Soon)**

```bash
docker-compose up
```

### Step 4: Verify Everything is Running

**Check MCP Servers:**
```bash
# Lipi-Scan Scribe
curl http://localhost:8000/health

# Scheme Sarthi
curl http://localhost:8001/health

# Sanskriti Liaison
curl http://localhost:8002/health
```

**Check Dashboard:**
Open browser: http://localhost:3000

### Step 5: Run Tests

**Test MCP Servers:**
```bash
# Sarthi Registry (34 tests)
cd mcp-servers/sarthi-registry-server
python -m pytest tests/ -v

# Sanskriti Liaison (25 tests)
cd mcp-servers/sanskriti-liaison-server
python -m pytest tests/ -v
```

**Test FHIR Models:**
```bash
cd shared/fhir-models
npm test
```

**Expected Output:**
```
✓ All tests passing (79+ tests)
✓ 100% pass rate
```

## Using the System

### 1. Access the Dashboard

Navigate to: http://localhost:3000

**Default Login (Development):**
- Username: `asha_worker_001`
- Password: `demo_password`

### 2. Upload a Medical Document

1. Click "Upload Document" button
2. Select or create a patient
3. Choose document type:
   - Prescription
   - Discharge Summary
   - Lab Report
4. Upload file (JPEG, PNG, or PDF)
5. Wait for processing

### 3. View Processing Results

**Document Processing Flow:**
1. **Upload** → Document stored in S3
2. **Extracting** → Lipi-Scan extracts text and entities
3. **Mapping** → Scheme Sarthi finds PM-JAY benefits
4. **Translating** → Sanskriti Liaison translates to regional language
5. **Complete** → All results available

### 4. Generate Voice Explanation

1. Open patient case
2. Click "Generate Voice Explanation"
3. Select language (Hindi, Tamil, Marathi)
4. Listen to or download audio

### 5. Test Offline Mode

1. Disconnect from internet (or use browser DevTools)
2. Dashboard continues to work
3. Upload documents (queued)
4. Reconnect → Automatic sync

## API Endpoints

### Lipi-Scan Scribe (Port 8000)

```bash
# Extract text from document
POST /extract_text
{
  "documentId": "doc_123"
}

# Identify clinical entities
POST /identify_entities
{
  "text": "Patient has Type 2 Diabetes..."
}

# Validate extraction
POST /validate_extraction
{
  "entities": {...}
}
```

### Scheme Sarthi (Port 8001)

```bash
# Search benefits
POST /search_benefits
{
  "icd10_codes": ["E11.9"],
  "snomed_codes": ["44054006"]
}

# Validate eligibility
POST /validate_eligibility
{
  "patient_id": "ABHA123456789",
  "benefits": {...}
}

# Get similar procedures
POST /get_similar_procedures
{
  "procedure": "Knee Replacement"
}
```

### Sanskriti Liaison (Port 8002)

```bash
# Translate medical content
POST /translate_medical
{
  "diagnosis": "Type 2 Diabetes",
  "treatment": "Metformin 500mg",
  "target_language": "hindi"
}

# Generate analogies
POST /generate_analogies
{
  "concept": "blood pressure",
  "context_type": "farming",
  "language": "hindi"
}

# Synthesize voice
POST /synthesize_voice
{
  "text": "आपको मधुमेह है",
  "language": "hindi"
}
```

## Troubleshooting

### MCP Server Won't Start

**Problem:** Port already in use
```bash
# Find process using port
lsof -i :8000

# Kill process
kill -9 <PID>
```

**Problem:** AWS credentials not found
```bash
# Configure AWS CLI
aws configure

# Or set environment variables
export AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID>
export AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY>
export AWS_REGION=us-east-1
```

### Dashboard Won't Load

**Problem:** API connection failed
- Check MCP servers are running
- Verify VITE_API_BASE_URL in .env
- Check browser console for errors

**Problem:** Build fails
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install
```

### Tests Failing

**Problem:** Import errors
```bash
# Ensure you're in correct directory
cd mcp-servers/sarthi-registry-server
python -m pytest tests/ -v
```

**Problem:** AWS service errors
- Check AWS credentials
- Verify service availability in your region
- Check IAM permissions

## Production Deployment

### AWS Infrastructure

**Required Services:**
- ECS/Fargate for MCP servers
- S3 for document storage
- CloudFront for dashboard
- API Gateway for routing
- Cognito for authentication
- RDS/DynamoDB for data storage

**Deployment Steps:**
1. Build Docker images for MCP servers
2. Push to ECR
3. Deploy to ECS
4. Build dashboard: `npm run build`
5. Deploy to S3 + CloudFront
6. Configure API Gateway
7. Set up Cognito user pool

### Environment-Specific Configuration

**Development:**
- Local MCP servers
- Mock AWS services
- Debug logging enabled

**Staging:**
- AWS services in test account
- Limited data
- Performance monitoring

**Production:**
- Full AWS infrastructure
- Real patient data
- HIPAA compliance
- Audit logging
- Backup and disaster recovery

## Monitoring

### Health Checks

```bash
# Check all services
curl http://localhost:8000/health  # Lipi-Scan
curl http://localhost:8001/health  # Sarthi
curl http://localhost:8002/health  # Sanskriti
```

### Logs

```bash
# View MCP server logs
tail -f mcp-servers/*/logs/*.log

# View dashboard logs
# Check browser console
```

### Metrics

- Document processing time
- API response times
- Error rates
- Offline sync queue size

## Support

### Documentation
- `README.md` - Project overview
- `IMPLEMENTATION_STATUS.md` - Current status
- `TASKS_9_10_SUMMARY.md` - Recent work
- Component-specific READMEs in each directory

### Getting Help
- Check logs for error messages
- Review test output
- Verify AWS service status
- Check environment variables

## Next Steps

After getting the system running:

1. **Test with real data** - Upload actual medical documents
2. **Verify translations** - Check Hindi/Tamil/Marathi output
3. **Test offline mode** - Disconnect and verify functionality
4. **Performance testing** - Load test with multiple documents
5. **Security review** - Audit access controls and encryption

---

**System Status:** ✅ Ready for Development  
**Components:** 3 MCP Servers + Dashboard + FHIR Models  
**Tests:** 79+ passing (100%)  
**Documentation:** Complete
