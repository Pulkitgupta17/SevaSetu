# 🚀 Start Here - SevaSetu AWS Integration

## Current Status: Ready to Use! ✅

Your system is configured and ready to use with **4 out of 5 AWS services running on real AWS**:

✅ Amazon Textract (OCR)  
✅ Amazon Comprehend Medical (Entity Extraction)  
✅ Amazon Bedrock (Translation)  
✅ Amazon Polly (Voice Synthesis)  
🔄 OpenSearch (Mock Mode - 5 sample benefits)

## Quick Start (4 Steps)

### Step 1: Start Backend API Server

```powershell
cd D:\coding\SevaSetu
.\start-backend.bat
```

This starts the FastAPI server at http://localhost:8000 that connects the dashboard to AWS services.

### Step 2: Start Dashboard (New Terminal)

```powershell
cd D:\coding\SevaSetu\dashboard
npm run dev
```

Dashboard will open at: http://localhost:5173

### Step 3: Test the System

1. Open http://localhost:5173
2. Login with test credentials
3. Upload a medical document (prescription, lab report, etc.)
4. Watch the magic happen:
   - ✅ Textract extracts text from image
   - ✅ Comprehend Medical finds medications, diagnoses
   - ✅ System matches 5 PM-JAY benefits (mock data)
   - ✅ Bedrock translates to Hindi/Tamil/Marathi
   - ✅ Polly generates voice explanation

## What's Working Right Now

### Document Processing (Real AWS)
- Upload medical documents
- OCR text extraction via Textract
- Clinical entity extraction via Comprehend Medical
- Medications, diagnoses, procedures identified

### Benefit Matching (Mock Data)
- 5 sample PM-JAY benefits available:
  1. Diabetes Management (₹5,000)
  2. Hypertension Management (₹3,000)
  3. Cataract Surgery (₹15,000)
  4. Knee Replacement (₹120,000)
  5. Cardiac Bypass (₹200,000)

### Translation (Real AWS)
- Translate to Hindi, Tamil, Marathi
- Cultural analogies generated
- Simplified medical language

### Voice Synthesis (Real AWS)
- Text-to-speech in Indian languages
- Natural-sounding voice (Kajal)

## Cost Tracking

Current usage costs (estimated):
- Textract: ~$0.0015 per page
- Comprehend Medical: ~$0.0001 per 100 characters
- Bedrock: ~$0.003 per 1K tokens
- Polly: ~$0.000004 per character

**Testing cost**: ~$5-10/month

## Optional: Deploy OpenSearch

If you want real PM-JAY benefit matching instead of mock data:

```powershell
cd infrastructure
npx cdk deploy SevasetuOpenSearchStack-dev --require-approval never
```

⏱️ Takes 15-20 minutes

Then update `mcp-servers/sarthi-registry-server/.env`:
```bash
MOCK_MODE=false
OPENSEARCH_ENDPOINT=<YOUR_OPENSEARCH_ENDPOINT>
```

## Troubleshooting

### Servers won't start
- Check Python is installed: `python --version`
- Check Node.js is installed: `node --version`
- Install dependencies: `pip install -r requirements.txt`

### AWS errors
- Verify credentials in `.env` files
- Check Bedrock model access in AWS Console
- Ensure services are available in us-east-1 region

### Dashboard errors
- Run `npm install` in dashboard folder
- Check MCP servers are running
- Verify API_BASE_URL in dashboard/.env

## Next Steps

1. ✅ Test with sample medical documents
2. ✅ Try different languages (Hindi, Tamil, Marathi)
3. ✅ Test voice generation
4. 📊 Monitor AWS costs in AWS Console
5. 🔧 Deploy OpenSearch when ready (optional)

## Documentation

- [AWS Integration Status](./AWS_INTEGRATION_STATUS.md) - Current state
- [AWS Integration Guide](./AWS_INTEGRATION_GUIDE.md) - Full guide
- [AWS Troubleshooting](./AWS_TROUBLESHOOTING.md) - Common issues
- [Quick AWS Setup](./QUICK_AWS_SETUP.md) - Setup guide

## Support

If you encounter issues:
1. Check [AWS_TROUBLESHOOTING.md](./AWS_TROUBLESHOOTING.md)
2. Review [AWS_INTEGRATION_STATUS.md](./AWS_INTEGRATION_STATUS.md)
3. Check CloudWatch logs in AWS Console

## Summary

**You're all set!** 🎉

Your SevaSetu system is running with real AWS services for document processing, translation, and voice synthesis. The PM-JAY benefit matching uses mock data (5 benefits) which is perfect for development and testing.

Start the servers, open the dashboard, and upload a medical document to see it in action!
