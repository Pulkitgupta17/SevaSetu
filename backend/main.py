"""
SevaSetu Backend API Server
Connects the dashboard to real AWS services via MCP service classes.
"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import os
import sys
from pathlib import Path
from typing import List, Optional
from datetime import datetime
import uuid

# Load .env before anything else
def _load_env():
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, value = line.partition("=")
                    os.environ.setdefault(key.strip(), value.strip())

_load_env()

# Add MCP server source paths so we can import their service classes directly
project_root = Path(__file__).parent.parent
for sub in ("lipi-scan-server", "sanskriti-liaison-server", "sarthi-registry-server"):
    sys.path.insert(0, str(project_root / "mcp-servers" / sub))

# ── Import MCP service classes ────────────────────────────────────────────────
try:
    from src.textract_service import TextractService
    from src.comprehend_medical_service import ComprehendMedicalService
except ImportError as e:
    print(f"⚠️  Could not import lipi-scan services: {e}")
    TextractService = None
    ComprehendMedicalService = None

try:
    from src.voice_service import VoiceService
except ImportError as e:
    print(f"⚠️  Could not import sanskriti voice service: {e}")
    VoiceService = None

try:
    from src.opensearch_service import OpenSearchService
    from src.models import MedicalCodes
except ImportError as e:
    print(f"⚠️  Could not import sarthi services: {e}")
    OpenSearchService = None
    MedicalCodes = None

from dynamodb_service import DynamoDBService

# ── AWS clients ───────────────────────────────────────────────────────────────
import boto3

REGION = os.getenv("AWS_REGION", "us-east-1")
S3_DOCUMENTS_BUCKET = os.getenv("S3_DOCUMENTS_BUCKET", "")
s3_client = boto3.client("s3", region_name=REGION)

# ── FastAPI app ───────────────────────────────────────────────────────────────
app = FastAPI(title="SevaSetu API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Initialise services ───────────────────────────────────────────────────────
db = DynamoDBService(region_name=REGION)

textract_service = None
comprehend_service = None
voice_service = None
opensearch_service = None

try:
    if TextractService:
        textract_service = TextractService(region_name=REGION)
        print("✅ Textract service initialized")
except Exception as e:
    print(f"⚠️  Textract service failed: {e}")

try:
    if ComprehendMedicalService:
        comprehend_service = ComprehendMedicalService(region_name=REGION)
        print("✅ Comprehend Medical service initialized")
except Exception as e:
    print(f"⚠️  Comprehend Medical service failed: {e}")

try:
    if VoiceService:
        voice_service = VoiceService(region=REGION)
        print("✅ Voice (Polly) service initialized")
except Exception as e:
    print(f"⚠️  Voice service failed: {e}")

try:
    if OpenSearchService:
        opensearch_service = OpenSearchService(region_name=REGION)
        mode = "mock" if opensearch_service.mock_mode else "real"
        print(f"✅ OpenSearch service initialized ({mode} mode)")
except Exception as e:
    print(f"⚠️  OpenSearch service failed: {e}")

# ── Helpers ───────────────────────────────────────────────────────────────────

def _benefit_to_frontend(b, score: float = 0.9) -> dict:
    """Map an OpenSearch Benefit object to the frontend shape."""
    return {
        "benefitId": b.package_code,
        "name": b.package_name,
        "description": b.procedure_name,
        "matchScore": score,
        "provider": "Public",
        "coverageAmount": b.package_rate,
        "eligibilityCriteria": b.eligibility_criteria or [],
        "voiceExplanation": None,
    }


def _doc_to_frontend(doc: dict) -> dict:
    """Map a stored document record to the frontend shape."""
    entities = doc.get("clinicalEntities", {})
    return {
        "documentId": doc["documentId"],
        "type": doc.get("documentType", "unknown"),
        "uploadedAt": doc.get("uploadedAt", ""),
        "s3Url": doc.get("s3Url", ""),
        "extractedData": {
            "medications": [m["name"] for m in entities.get("medications", [])],
            "conditions": [d["name"] for d in entities.get("diagnoses", [])],
        },
    }


def _build_case_response(case: dict) -> dict:
    """Build the full case response including patient, documents, and benefits."""
    patient_id = case["patientId"]
    patient = db.get_patient(patient_id) or {
        "patientId": patient_id,
        "id": patient_id,
        "name": "Unknown Patient",
        "abhaId": patient_id,
        "age": 0,
        "gender": "unknown",
        "location": "",
        "conditions": [],
    }

    # Normalise patient shape
    patient.setdefault("id", patient.get("patientId", patient_id))
    patient.setdefault("location", patient.get("village", ""))
    patient.setdefault("conditions", [])

    # Load documents for this patient
    raw_docs = db.get_documents_for_patient(patient_id)
    documents = [_doc_to_frontend(d) for d in raw_docs]

    # Aggregate benefits from all documents
    matched_benefits = []
    seen_ids: set = set()
    for doc in raw_docs:
        for b in doc.get("benefits", {}).get("directMatches", []):
            bid = b.get("benefitId") or b.get("packageCode", "")
            if bid not in seen_ids:
                seen_ids.add(bid)
                matched_benefits.append(b)

    return {
        "patientId": patient_id,
        "patient": patient,
        "documents": documents,
        "benefits": {"matched": matched_benefits},
        "status": case.get("status", "processing"),
        "lastUpdated": case.get("lastUpdated", case.get("createdAt", datetime.now().isoformat())),
    }


async def _upload_to_s3(file_bytes: bytes, document_id: str, filename: str) -> str:
    """Upload document bytes to S3 and return the s3:// URL."""
    if not S3_DOCUMENTS_BUCKET:
        return ""
    key = f"uploads/{document_id}/{filename}"
    s3_client.put_object(Bucket=S3_DOCUMENTS_BUCKET, Key=key, Body=file_bytes)
    return f"s3://{S3_DOCUMENTS_BUCKET}/{key}"


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
@app.get("/")
async def health():
    return {
        "status": "healthy",
        "service": "SevaSetu API",
        "version": "1.0.0",
        "services": {
            "textract": "ready" if textract_service else "not available",
            "comprehend_medical": "ready" if comprehend_service else "not available",
            "polly": "ready" if voice_service else "not available",
            "opensearch": (
                "mock" if (opensearch_service and opensearch_service.mock_mode)
                else "ready" if opensearch_service
                else "not available"
            ),
            "dynamodb": "ready",
        },
    }


# ── Patients ──────────────────────────────────────────────────────────────────

@app.get("/patients")
async def get_patients():
    return db.list_patients()


@app.get("/patients/search")
async def search_patients(q: str = ""):
    return db.search_patients(q) if q else db.list_patients()


@app.get("/patients/{patient_id}")
async def get_patient(patient_id: str):
    patient = db.get_patient(patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    patient.setdefault("id", patient.get("patientId", patient_id))
    patient.setdefault("location", patient.get("village", ""))
    return patient


@app.post("/patients", status_code=201)
async def create_patient(patient: dict):
    if "patientId" not in patient:
        patient["patientId"] = str(uuid.uuid4())
    patient.setdefault("id", patient["patientId"])
    patient["createdAt"] = datetime.now().isoformat()
    db.put_patient(patient)
    return patient


# ── Cases ─────────────────────────────────────────────────────────────────────

@app.get("/cases")
async def get_cases():
    cases = db.list_cases()
    return [_build_case_response(c) for c in cases]


@app.get("/cases/{patient_id}")
async def get_case(patient_id: str):
    case = db.get_case(patient_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return _build_case_response(case)


# ── Documents ─────────────────────────────────────────────────────────────────

@app.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    patientId: str = Form(...),
    documentType: str = Form(...),
):
    """Upload and process a medical document through the full AWS pipeline."""
    if not textract_service or not comprehend_service or not opensearch_service:
        raise HTTPException(
            status_code=503,
            detail="Required AWS services not available. Check server logs.",
        )

    try:
        document_id = str(uuid.uuid4())
        file_bytes = await file.read()

        # 1. Upload to S3
        s3_url = await _upload_to_s3(file_bytes, document_id, file.filename or "document")
        print(f"📦 Uploaded to S3: {s3_url or '(no S3 bucket configured)'}")

        # 2. Extract text with Textract
        print(f"📄 Running Textract on document {document_id}…")
        extracted_text = await textract_service.extract_text_from_bytes(
            document_bytes=file_bytes,
            document_id=document_id,
        )

        # 3. Extract clinical entities with Comprehend Medical
        print("🏥 Extracting clinical entities…")
        clinical_entities = await comprehend_service.extract_entities(
            text=extracted_text.raw_text
        )

        # 4. Match PM-JAY benefits (mock or real OpenSearch)
        print("💰 Matching PM-JAY benefits…")
        icd10_codes = [d.icd10_code for d in clinical_entities.diagnoses if d.icd10_code]
        snomed_codes = [d.snomed_code for d in clinical_entities.diagnoses if d.snomed_code]
        medical_codes = MedicalCodes(
            icd10_codes=icd10_codes,
            snomed_codes=snomed_codes,
            procedure_codes=[],
        )
        raw_benefits = await opensearch_service.search_benefits_by_codes(medical_codes)

        # Build document record
        direct_matched = [_benefit_to_frontend(b, 0.9) for b in raw_benefits["direct_matches"]]
        related_matched = [_benefit_to_frontend(b, 0.7) for b in raw_benefits["related_benefits"]]

        doc_record = {
            "documentId": document_id,
            "patientId": patientId,
            "documentType": documentType,
            "fileName": file.filename,
            "uploadedAt": datetime.now().isoformat(),
            "status": "processed",
            "s3Url": s3_url,
            "extractedText": extracted_text.raw_text,
            "confidence": extracted_text.confidence,
            "clinicalEntities": {
                "medications": [
                    {"name": m.name, "genericName": m.generic_name, "confidence": m.confidence}
                    for m in clinical_entities.medications
                ],
                "diagnoses": [
                    {"name": d.name, "confidence": d.confidence, "icd10Code": d.icd10_code, "snomedCode": d.snomed_code}
                    for d in clinical_entities.diagnoses
                ],
                "procedures": [
                    {"name": p.name, "confidence": p.confidence}
                    for p in clinical_entities.procedures
                ],
            },
            "benefits": {
                "directMatches": direct_matched,
                "relatedBenefits": related_matched,
            },
        }
        db.put_document(doc_record)

        # Create / update case
        existing_case = db.get_case(patientId)
        if existing_case:
            db.update_case(patientId, {
                "status": "completed",
                "lastUpdated": datetime.now().isoformat(),
            })
        else:
            db.put_case({
                "patientId": patientId,
                "status": "completed",
                "createdAt": datetime.now().isoformat(),
                "lastUpdated": datetime.now().isoformat(),
            })

        print("✅ Document processed successfully!")
        return {
            "success": True,
            "documentId": document_id,
            "message": "Document processed successfully",
        }

    except Exception as e:
        print(f"❌ Error processing document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/{document_id}/status")
async def get_document_status(document_id: str):
    doc = db.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


# ── Benefits ──────────────────────────────────────────────────────────────────

@app.get("/benefits/{patient_id}")
async def get_benefits(patient_id: str):
    docs = db.get_documents_for_patient(patient_id)
    direct: list = []
    related: list = []
    for doc in docs:
        b = doc.get("benefits", {})
        direct.extend(b.get("directMatches", []))
        related.extend(b.get("relatedBenefits", []))
    total = sum(b.get("coverageAmount", 0) for b in direct)
    return {
        "patientId": patient_id,
        "directMatches": direct,
        "relatedBenefits": related,
        "totalCoverage": total,
        "eligibilityRequirements": [],
    }


# ── Voice ─────────────────────────────────────────────────────────────────────

@app.post("/voice/generate")
async def generate_voice(request: dict):
    patient_id = request.get("patientId", "")
    language = request.get("language", "hindi")

    if not voice_service:
        raise HTTPException(status_code=503, detail="Voice service not available")

    case = db.get_case(patient_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    docs = db.get_documents_for_patient(patient_id)
    text = (
        f"आपका मामला संसाधित हो गया है। {len(docs)} दस्तावेज़ अपलोड किए गए।"
        if language == "hindi"
        else f"Your case has been processed. {len(docs)} document(s) uploaded."
    )

    audio = voice_service.synthesize_speech(text=text, language=language)

    return {
        "success": True,
        "audioUrl": audio.audio_url,
        "language": audio.language,
        "duration": audio.duration_seconds,
        "message": f"Voice explanation generated in {language}",
    }


# ── Sync ──────────────────────────────────────────────────────────────────────

@app.post("/sync")
async def sync(data: dict):
    return {"success": True, "synced": len(data)}


# ── Entrypoint ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("🚀 Starting SevaSetu Backend API Server…")
    print("📍 http://localhost:8000")
    print("📚 API docs: http://localhost:8000/docs")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True, log_level="info")
