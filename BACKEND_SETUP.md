# Backend API Server Setup

## What is the Backend Server?

The backend API server is a FastAPI application that:
- Receives HTTP requests from the dashboard (browser)
- Calls AWS services (Textract, Comprehend Medical, Bedrock, Polly, OpenSearch)
- Returns processed data to the dashboard

## Why Do We Need It?

The dashboard runs in the browser and can't directly call AWS services or MCP servers. The backend acts as a bridge:

```
Dashboard (Browser) → Backend API → AWS Services
                                  → MCP Services
```

## Quick Start

### 1. Install Dependencies

```powershell
cd backend
pip install -r requirements.txt
```

### 2. Start the Server

```powershell
# From project root
.\start-backend.bat

# Or manually
cd backend
python main.py
```

### 3. Verify It's Running

Open http://localhost:8000 in your browser. You should see:

```json
{
  "status": "healthy",
  "service": "SevaSetu API",
  "version": "1.0.0",
  "services": {
    "textract": "ready",
    "comprehend_medical": "ready",
    "bedrock": "ready",
    "polly": "ready",
    "opensearch": "mock"
  }
}
```

### 4. Check API Documentation

Open http://localhost:8000/docs to see interactive API documentation.

## API Endpoints

### Health Check
```
GET /
```

### Upload Document
```
POST /documents/upload
Content-Type: multipart/form-data

Parameters:
- file: Medical document (image/PDF)
- patientId: Patient ABHA ID
- documentType: prescription|lab_report|discharge_summary
```

### Get Document Status
```
GET /documents/{document_id}/status
```

### Get Patient Cases
```
GET /cases
GET /cases/{patient_id}
```

### Get Benefits
```
GET /benefits/{patient_id}
```

### Generate Voice
```
POST /voice/generate
Content-Type: application/json

Body:
{
  "patientId": "ABHA-123",
  "language": "hindi"
}
```

## Configuration

Edit `backend/.env`:

```bash
# AWS Configuration
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=<YOUR_AWS_ACCESS_KEY_ID>
AWS_SECRET_ACCESS_KEY=<YOUR_AWS_SECRET_ACCESS_KEY>

# Server Configuration
PORT=8000
HOST=0.0.0.0

# Mock Mode (for OpenSearch)
MOCK_MODE=true
```

## Troubleshooting

### Port 8000 Already in Use

```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process
taskkill /PID <process_id> /F
```

### Import Errors

Make sure you're in the backend directory:
```powershell
cd backend
python main.py
```

### AWS Credentials Not Found

Set environment variables:
```powershell
$env:AWS_ACCESS_KEY_ID="<YOUR_AWS_ACCESS_KEY_ID>"
$env:AWS_SECRET_ACCESS_KEY="<YOUR_AWS_SECRET_ACCESS_KEY>"
$env:AWS_REGION="us-east-1"
```

### CORS Errors

The backend allows requests from:
- http://localhost:5173 (Vite dev server)
- http://localhost:3000 (alternative)

If your dashboard runs on a different port, update `main.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:YOUR_PORT"],
    ...
)
```

## Development

### Hot Reload

The server runs with `reload=True`, so changes to `main.py` will automatically restart the server.

### Add New Endpoints

Edit `backend/main.py` and add new FastAPI routes:

```python
@app.get("/my-endpoint")
async def my_endpoint():
    return {"message": "Hello"}
```

### Test Endpoints

Use the interactive docs at http://localhost:8000/docs or use curl:

```powershell
# Health check
curl http://localhost:8000/

# Upload document
curl -X POST http://localhost:8000/documents/upload `
  -F "file=@prescription.jpg" `
  -F "patientId=ABHA-123" `
  -F "documentType=prescription"
```

## Architecture

```
┌─────────────┐
│  Dashboard  │ (React, Port 5173)
│  (Browser)  │
└──────┬──────┘
       │ HTTP
       ▼
┌─────────────┐
│   Backend   │ (FastAPI, Port 8000)
│  API Server │
└──────┬──────┘
       │
       ├─────► Textract (AWS)
       ├─────► Comprehend Medical (AWS)
       ├─────► Bedrock (AWS)
       ├─────► Polly (AWS)
       └─────► OpenSearch (Mock/AWS)
```

## Production Deployment

For production, consider:

1. **Use a production ASGI server**:
   ```bash
   gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app
   ```

2. **Add authentication**:
   - JWT tokens
   - API keys
   - OAuth2

3. **Add database**:
   - Replace in-memory storage
   - Use PostgreSQL or DynamoDB

4. **Add caching**:
   - Redis for frequently accessed data
   - Reduce AWS API calls

5. **Add monitoring**:
   - CloudWatch logs
   - Application metrics
   - Error tracking (Sentry)

6. **Environment variables**:
   - Use AWS Secrets Manager
   - Don't commit credentials

## Next Steps

1. ✅ Start the backend server
2. ✅ Start the dashboard
3. ✅ Upload a test document
4. 📊 Monitor logs for errors
5. 🔧 Customize endpoints as needed
