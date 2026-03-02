"""
SevaSetu Backend API Server
Connects the dashboard to MCP servers
"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import os
import sys
from pathlib import Path
from typing import List, Optional
import asyncio
import base64
from datetime import datetime
import uuid

# Add MCP server paths to Python path
project_root = Path(__file__).parent.parent
lipi_scan_path = project_root / "mcp-servers" / "lipi-scan-server"
sanskriti_path = project_root / "mcp-servers" / "sanskriti-liaison-server"
sarthi_path = project_root / "mcp-servers" / "sarthi-registry-server"

sys.path.insert(0, str(lipi_scan_path))
sys.path.insert(0, str(sanskriti_path))
sys.path.insert(0, str(sarthi_path))

# Now import from src
try:
    from src.textract_service import TextractService
    from src.comprehend_medical_service import ComprehendMedicalService
    from src.models import ClinicalEntities, ExtractedText
except ImportError as e:
    print(f"Warning: Could not import lipi-scan services: {e}")
    TextractService = None
    ComprehendMedicalService = None

try:
    from src.bedrock_translator import BedrockTranslator
    from src.voice_service import VoiceService
except ImportError as e:
    print(f"Warning: Could not import sanskriti services: {e}")
    BedrockTranslator = None
    VoiceService = None

try:
    from src.opensearch_service import OpenSearchService
    from src.models import MedicalCodes
except ImportError as e:
    print(f"Warning: Could not import sarthi services: {e}")
    OpenSearchService = None
    MedicalCodes = None

app = FastAPI(title="SevaSetu API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services (with error handling)
textract_service = None
comprehend_service = None
bedrock_translator = None
voice_service = None
opensearch_service = None

try:
    if TextractService:
        textract_service = TextractService(region_name=os.getenv("AWS_REGION", "us-east-1"))
        print("✅ Textract service initialized")
except Exception as e:
    print(f"⚠️  Textract service failed to initialize: {e}")

try:
    if ComprehendMedicalService:
        comprehend_service = ComprehendMedicalService(region_name=os.getenv("AWS_REGION", "us-east-1"))
        print("✅ Comprehend Medical service initialized")
except Exception as e:
    print(f"⚠️  Comprehend Medical service failed to initialize: {e}")

try:
    if BedrockTranslator:
        bedrock_translator = BedrockTranslator(region=os.getenv("AWS_REGION", "us-east-1"))
        print("✅ Bedrock translator initialized")
except Exception as e:
    print(f"⚠️  Bedrock translator failed to initialize: {e}")

try:
    if VoiceService:
        voice_service = VoiceService(region=os.getenv("AWS_REGION", "us-east-1"))
        print("✅ Voice service initialized")
except Exception as e:
    print(f"⚠️  Voice service failed to initialize: {e}")

try:
    if OpenSearchService:
        opensearch_service = OpenSearchService(region_name=os.getenv("AWS_REGION", "us-east-1"))
        print("✅ OpenSearch service initialized")
except Exception as e:
    print(f"⚠️  OpenSearch service failed to initialize: {e}")

# In-memory storage (replace with database in production)
patients_db = {}
cases_db = {}
documents_db = {}


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "SevaSetu API",
        "version": "1.0.0",
        "services": {
            "textract": "ready" if textract_service else "not available",
            "comprehend_medical": "ready" if comprehend_service else "not available",
            "bedrock": "ready" if bedrock_translator else "not available",
            "polly": "ready" if voice_service else "not available",
            "opensearch": "ready" if opensearch_service and not opensearch_service.mock_mode else "mock" if opensearch_service else "not available"
        }
    }


@app.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    patientId: str = Form(...),
    documentType: str = Form(...)
):
    """Upload and process a medical document"""
    
    # Check if services are available
    if not textract_service or not comprehend_service or not opensearch_service:
        raise HTTPException(
            status_code=503,
            detail="Required services not available. Check server logs."
        )
    
    try:
        # Generate document ID
        document_id = str(uuid.uuid4())
        
        # Read file content
        file_content = await file.read()
        
        # Step 1: Extract text using Textract
        print(f"📄 Processing document {document_id} with Textract...")
        extracted_text = await textract_service.extract_text_from_bytes(
            document_bytes=file_content,
            document_id=document_id
        )
        
        # Step 2: Extract clinical entities using Comprehend Medical
        print(f"🏥 Extracting clinical entities...")
        clinical_entities = await comprehend_service.extract_entities(
            text=extracted_text.raw_text
        )
        
        # Step 3: Match PM-JAY benefits
        print(f"💰 Matching PM-JAY benefits...")
        
        # Collect medical codes
        icd10_codes = []
        snomed_codes = []
        
        for diagnosis in clinical_entities.diagnoses:
            if diagnosis.icd10_code:
                icd10_codes.append(diagnosis.icd10_code)
            if diagnosis.snomed_code:
                snomed_codes.append(diagnosis.snomed_code)
        
        medical_codes = MedicalCodes(
            icd10_codes=icd10_codes,
            snomed_codes=snomed_codes,
            procedure_codes=[]
        )
        
        benefits = await opensearch_service.search_benefits_by_codes(medical_codes)
        
        # Store document
        documents_db[document_id] = {
            "id": document_id,
            "patientId": patientId,
            "documentType": documentType,
            "fileName": file.filename,
            "uploadedAt": datetime.now().isoformat(),
            "status": "processed",
            "extractedText": extracted_text.raw_text,
            "confidence": extracted_text.confidence,
            "clinicalEntities": {
                "medications": [
                    {
                        "name": med.name,
                        "genericName": med.generic_name,
                        "confidence": med.confidence
                    }
                    for med in clinical_entities.medications
                ],
                "diagnoses": [
                    {
                        "name": diag.name,
                        "confidence": diag.confidence,
                        "icd10Code": diag.icd10_code,
                        "snomedCode": diag.snomed_code
                    }
                    for diag in clinical_entities.diagnoses
                ],
                "procedures": [
                    {
                        "name": proc.name,
                        "confidence": proc.confidence
                    }
                    for proc in clinical_entities.procedures
                ]
            },
            "benefits": {
                "directMatches": [
                    {
                        "packageCode": b.package_code,
                        "packageName": b.package_name,
                        "procedureName": b.procedure_name,
                        "packageRate": b.package_rate,
                        "preAuthRequired": b.pre_auth_required,
                        "specialty": b.specialty
                    }
                    for b in benefits["direct_matches"]
                ],
                "relatedBenefits": [
                    {
                        "packageCode": b.package_code,
                        "packageName": b.package_name,
                        "procedureName": b.procedure_name,
                        "packageRate": b.package_rate,
                        "specialty": b.specialty
                    }
                    for b in benefits["related_benefits"]
                ]
            }
        }
        
        # Create or update patient case
        if patientId not in cases_db:
            cases_db[patientId] = {
                "patientId": patientId,
                "documents": [],
                "status": "processing",
                "createdAt": datetime.now().isoformat()
            }
        
        cases_db[patientId]["documents"].append(document_id)
        cases_db[patientId]["status"] = "completed"
        
        print(f"✅ Document processed successfully!")
        
        return {
            "success": True,
            "documentId": document_id,
            "message": "Document processed successfully",
            "data": documents_db[document_id]
        }
        
    except Exception as e:
        print(f"❌ Error processing document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/{document_id}/status")
async def get_document_status(document_id: str):
    """Get document processing status"""
    if document_id not in documents_db:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return documents_db[document_id]


@app.get("/cases")
async def get_cases():
    """Get all patient cases"""
    return list(cases_db.values())


@app.get("/cases/{patient_id}")
async def get_case(patient_id: str):
    """Get a specific patient case"""
    if patient_id not in cases_db:
        raise HTTPException(status_code=404, detail="Case not found")
    
    case = cases_db[patient_id].copy()
    
    # Add document details
    case["documentDetails"] = [
        documents_db[doc_id] for doc_id in case["documents"]
        if doc_id in documents_db
    ]
    
    return case


@app.get("/benefits/{patient_id}")
async def get_benefits(patient_id: str):
    """Get PM-JAY benefits for a patient"""
    if patient_id not in cases_db:
        raise HTTPException(status_code=404, detail="Case not found")
    
    # Aggregate benefits from all documents
    all_benefits = {
        "directMatches": [],
        "relatedBenefits": []
    }
    
    for doc_id in cases_db[patient_id]["documents"]:
        if doc_id in documents_db:
            doc = documents_db[doc_id]
            if "benefits" in doc:
                all_benefits["directMatches"].extend(doc["benefits"]["directMatches"])
                all_benefits["relatedBenefits"].extend(doc["benefits"]["relatedBenefits"])
    
    return all_benefits


@app.post("/voice/generate")
async def generate_voice(request: dict):
    """Generate voice explanation"""
    patient_id = request.get("patientId")
    language = request.get("language", "hindi")
    
    if patient_id not in cases_db:
        raise HTTPException(status_code=404, detail="Case not found")
    
    # Get patient data
    case = cases_db[patient_id]
    
    # Generate simple text summary
    text = f"Patient case summary. {len(case['documents'])} documents processed."
    
    # Generate voice
    audio_content = voice_service.synthesize_speech(
        text=text,
        language=language
    )
    
    return {
        "audioUrl": audio_content.audio_url,
        "duration": audio_content.duration_seconds,
        "format": audio_content.format,
        "language": audio_content.language
    }


@app.get("/patients")
async def get_patients():
    """Get all patients"""
    return list(patients_db.values())


@app.get("/patients/{patient_id}")
async def get_patient(patient_id: str):
    """Get a specific patient"""
    if patient_id not in patients_db:
        # Return mock patient data
        return {
            "id": patient_id,
            "name": "Test Patient",
            "abhaId": patient_id,
            "age": 45,
            "gender": "M"
        }
    
    return patients_db[patient_id]


if __name__ == "__main__":
    print("🚀 Starting SevaSetu Backend API Server...")
    print("📍 Server will be available at: http://localhost:8000")
    print("📚 API docs at: http://localhost:8000/docs")
    print("")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
