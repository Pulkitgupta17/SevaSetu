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

# ── Import MCP service classes via direct file paths (avoids src/ name conflict) ─
import importlib.util as _ilu

def _load(alias: str, filepath: str):
    """Load a Python module from an absolute file path and register it."""
    spec = _ilu.spec_from_file_location(alias, filepath)
    mod = _ilu.module_from_spec(spec)
    sys.modules[alias] = mod
    spec.loader.exec_module(mod)
    return mod

project_root = Path(__file__).parent.parent
_mcp = project_root / "mcp-servers"

# Pre-load all src packages so relative imports inside them resolve correctly
def _load_src_pkg(pkg_alias: str, src_dir: Path):
    """Register a src/ directory as a named package so intra-package imports work."""
    spec = _ilu.spec_from_file_location(
        pkg_alias, str(src_dir / "__init__.py"),
        submodule_search_locations=[str(src_dir)],
    )
    mod = _ilu.module_from_spec(spec)
    mod.__path__ = [str(src_dir)]
    mod.__package__ = pkg_alias
    sys.modules[pkg_alias] = mod
    spec.loader.exec_module(mod)
    return mod

try:
    _load_src_pkg("lipi_src", _mcp / "lipi-scan-server" / "src")
    _load("lipi_src.models",                      str(_mcp / "lipi-scan-server" / "src" / "models.py"))
    _load("lipi_src.medical_code_mapper",         str(_mcp / "lipi-scan-server" / "src" / "medical_code_mapper.py"))
    _textract_mod   = _load("lipi_src.textract_service",          str(_mcp / "lipi-scan-server" / "src" / "textract_service.py"))
    _comprehend_mod = _load("lipi_src.comprehend_medical_service", str(_mcp / "lipi-scan-server" / "src" / "comprehend_medical_service.py"))
    TextractService = _textract_mod.TextractService
    ComprehendMedicalService = _comprehend_mod.ComprehendMedicalService
    print("✅ Lipi-scan services (Textract + Comprehend Medical) loaded")
except Exception as e:
    print(f"⚠️  Could not import lipi-scan services: {e}")
    TextractService = None
    ComprehendMedicalService = None

try:
    _load_src_pkg("voice_src", _mcp / "sanskriti-liaison-server" / "src")
    _load("voice_src.models", str(_mcp / "sanskriti-liaison-server" / "src" / "models.py"))
    _voice_mod = _load("voice_src.voice_service", str(_mcp / "sanskriti-liaison-server" / "src" / "voice_service.py"))
    VoiceService = _voice_mod.VoiceService
    print("✅ Sanskriti voice service (Polly) loaded")
except Exception as e:
    print(f"⚠️  Could not import sanskriti voice service: {e}")
    VoiceService = None

try:
    _load_src_pkg("sarthi_src", _mcp / "sarthi-registry-server" / "src")
    _sarthi_models  = _load("sarthi_src.models",            str(_mcp / "sarthi-registry-server" / "src" / "models.py"))
    _load("sarthi_src.data_source_verifier",                str(_mcp / "sarthi-registry-server" / "src" / "data_source_verifier.py"))
    _opensearch_mod = _load("sarthi_src.opensearch_service", str(_mcp / "sarthi-registry-server" / "src" / "opensearch_service.py"))
    OpenSearchService = _opensearch_mod.OpenSearchService
    MedicalCodes = _sarthi_models.MedicalCodes
    print("✅ Sarthi registry service (OpenSearch) loaded")
except Exception as e:
    print(f"⚠️  Could not import sarthi services: {e}")
    OpenSearchService = None
    MedicalCodes = None

from dynamodb_service import DynamoDBService

# ── AWS clients ───────────────────────────────────────────────────────────────
import boto3

REGION = os.getenv("AWS_REGION", "us-east-1")
S3_DOCUMENTS_BUCKET = os.getenv("S3_DOCUMENTS_BUCKET", "")
s3_client = boto3.client("s3", region_name=REGION)
bedrock_client = boto3.client("bedrock-runtime", region_name=REGION)

# ── FastAPI app ───────────────────────────────────────────────────────────────
app = FastAPI(title="SevaSetu API", version="1.0.0")

# Allowed CORS origins — read from env var first, then fall back to hardcoded list
_cors_env = os.getenv("CORS_ALLOWED_ORIGINS", "")
_cors_origins: list = [o.strip() for o in _cors_env.split(",") if o.strip()] if _cors_env else []
# Always include local dev origins and the production CloudFront URL
for _origin in [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
    "https://doknb09dw9kjy.cloudfront.net",
]:
    if _origin not in _cors_origins:
        _cors_origins.append(_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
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
        "name": case.get("patientName") or patient_id,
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

    # Aggregate conditions from all documents into the patient object so the card displays them
    aggregated_conditions = list(patient.get("conditions") or [])
    seen_cond = {c.lower() for c in aggregated_conditions}
    for doc in raw_docs:
        for d in doc.get("clinicalEntities", {}).get("diagnoses", []):
            nm = (d.get("name") or "").strip()
            if nm and nm.lower() not in seen_cond:
                seen_cond.add(nm.lower())
                aggregated_conditions.append(nm)
    patient["conditions"] = aggregated_conditions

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
    try:
        s3_client.put_object(Bucket=S3_DOCUMENTS_BUCKET, Key=key, Body=file_bytes)
        return f"s3://{S3_DOCUMENTS_BUCKET}/{key}"
    except Exception as e:
        print(f"⚠️  S3 upload skipped (bucket may not exist yet): {e}")
        return ""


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
            "bedrock": os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0"),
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
    patientName: str = Form(default=""),
    patientAge: str = Form(default=""),
    patientGender: str = Form(default=""),
    patientVillage: str = Form(default=""),
    patientOccupation: str = Form(default=""),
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
                "dosages": [
                    {"medication": d.medication, "amount": d.amount, "frequency": d.frequency, "confidence": d.confidence}
                    for d in clinical_entities.dosages
                ],
            },
            "benefits": {
                "directMatches": direct_matched,
                "relatedBenefits": related_matched,
            },
        }
        db.put_document(doc_record)

        # Build patient profile from form data
        patient_profile = {
            "patientId": patientId,
            "name": patientName or patientId,
            "abhaId": patientId,
            "age": int(patientAge) if patientAge.isdigit() else 0,
            "gender": patientGender,
            "village": patientVillage,
            "location": patientVillage,
            "occupation": patientOccupation,
            "conditions": [],
        }
        db.put_patient(patient_profile)

        # Create / update case
        existing_case = db.get_case(patientId)
        if existing_case:
            db.update_case(patientId, {
                "status": "completed",
                "lastUpdated": datetime.now().isoformat(),
                "patientName": patientName or existing_case.get("patientName", patientId),
            })
        else:
            db.put_case({
                "patientId": patientId,
                "patientName": patientName or patientId,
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


# ── Bedrock-powered dynamic Hindi explainer ───────────────────────────────────

import json as _json

def _generate_hindi_explanation_bedrock(
    patient_name: str,
    conditions: list,
    medications: list,
    benefits_list: list,
    patient_age: int = 0,
    patient_gender: str = "",
    patient_village: str = "",
    patient_occupation: str = "",
    dosages: dict = None,
) -> str:
    """
    Use Amazon Bedrock (Claude) to dynamically generate a personalized,
    educational Hindi voice explanation for the patient — based on their
    actual diagnosis, medications, and background.
    Falls back to a structured template if Bedrock is unavailable.
    """
    age_str = f"{patient_age} वर्ष" if patient_age else ""
    gender_map = {"male": "पुरुष", "female": "महिला", "other": "अन्य"}
    gender_str = gender_map.get((patient_gender or "").lower(), "")
    village_str = patient_village or ""

    # Map occupation code to Hindi + English label for the prompt
    occupation_map = {
        "farmer": "किसान (Farmer)",
        "daily_wage_worker": "दिहाड़ी मज़दूर (Daily Wage Worker)",
        "construction_worker": "राजमिस्त्री / निर्माण मज़दूर (Construction Worker)",
        "homemaker": "गृहिणी (Homemaker)",
        "shopkeeper": "दुकानदार (Shopkeeper)",
        "teacher": "शिक्षक (Teacher)",
        "driver": "वाहन चालक (Driver)",
        "student": "छात्र (Student)",
        "retired": "सेवानिवृत्त (Retired)",
        "other": "",
    }
    occupation_str = occupation_map.get(patient_occupation or "", patient_occupation or "")

    conditions_str = ", ".join(conditions) if conditions else "कोई निदान नहीं"

    # Build medications string — include dosage if available
    dosages = dosages or {}
    if medications:
        med_parts = []
        for med in medications:
            dosage_info = dosages.get(med.lower(), "")
            med_parts.append(f"{med} ({dosage_info})" if dosage_info else med)
        medications_str = ", ".join(med_parts)
    else:
        medications_str = "कोई दवाई नहीं"

    benefits_str = ", ".join(benefits_list) if benefits_list else "कोई नहीं"

    # Build patient context line — only include fields that are known
    context_parts = []
    if age_str: context_parts.append(f"Age: {age_str}")
    if gender_str: context_parts.append(f"Gender: {gender_str}")
    if village_str: context_parts.append(f"Village/Town: {village_str}")
    if occupation_str: context_parts.append(f"Occupation: {occupation_str}")
    patient_context = "\n".join(f"- {p}" for p in context_parts) if context_parts else "- No additional details"

    # Build the analogy instruction based on actual occupation
    if patient_occupation == "farmer":
        analogy_instruction = "Use analogies related to FARMING — crops, irrigation, soil, seasons, harvest."
    elif patient_occupation == "construction_worker":
        analogy_instruction = "Use analogies related to CONSTRUCTION — bricks, cement, foundations, tools."
    elif patient_occupation == "daily_wage_worker":
        analogy_instruction = "Use analogies related to DAILY LABOUR — tools, wages, energy, working hard."
    elif patient_occupation == "homemaker":
        analogy_instruction = "Use analogies related to HOUSEHOLD work — cooking, cleaning, maintaining the home."
    elif patient_occupation == "shopkeeper":
        analogy_instruction = "Use analogies related to RUNNING A SHOP — stock, balance, accounts, customers."
    elif patient_occupation == "driver":
        analogy_instruction = "Use analogies related to DRIVING — engine maintenance, fuel, road, vehicle care."
    elif patient_occupation == "teacher":
        analogy_instruction = "Use analogies related to TEACHING — lessons, practice, learning step by step."
    elif patient_occupation == "student":
        analogy_instruction = "Use analogies related to STUDYING — exams, preparation, focus, nutrition for brain."
    else:
        analogy_instruction = "Use simple, clear analogies that anyone can understand — such as comparing the body to a machine that needs the right fuel, or water pipes that need to stay clean, or a garden that needs proper care."

    prompt = f"""You are a warm, compassionate healthcare communication assistant helping ASHA (Accredited Social Health Activist) workers in rural India explain medical prescriptions to patients in simple Hindi.

Patient details:
- Name: {patient_name}
{patient_context}
- Diagnosed conditions: {conditions_str}
- Prescribed medications: {medications_str}
- PM-JAY government scheme benefits available: {benefits_str}

Write a voice explanation in HINDI (Devanagari script only) that the ASHA worker will read aloud to this patient. Follow this structure:

1. Warm greeting using the patient's name with full respect — acknowledge their wisdom and strength in seeking medical care
2. For EACH diagnosed condition: explain in 2-3 simple sentences what is happening inside their body. {analogy_instruction} The analogy must feel natural and dignified — treat them as an intelligent, capable person who simply needs clear information.
3. For EACH prescribed medication: explain (a) what it does for their specific condition, (b) when and how much to take if dosage is mentioned, (c) one helpful tip (e.g., take with food, don't skip). Be specific and practical — do NOT just say "take it regularly".
4. Give 3-4 practical daily tips specific to their conditions (what to eat, what to avoid, helpful activities, warning signs that need immediate doctor visit)
5. If PM-JAY benefits are available, mention each one by name, clearly state treatment is FREE at government empanelled hospitals, and remind them to carry their Aadhaar card.
6. Close with a warm, positive, uplifting message — use an empowering analogy connected to their occupation or daily work. Celebrate the strength and good judgment they have shown by seeking care.

STRICT RULES:
- Write ONLY in Hindi (Devanagari script)
- Use warm, respectful language — as if a caring elder sibling is speaking
- NEVER use language that implies poverty, helplessness, struggle, financial burden, or pity
- NEVER use words like गरीब (poor), बेचारे (unfortunate), परेशानी (hardship) in a negative frame
- Always frame their situation with strength and dignity (e.g., "आप बहुत समझदार हैं", "आपने सही कदम उठाया")
- Do NOT use bullet points, numbers, lists, or markdown — write as natural flowing speech
- 220-300 words total
- Output only the Hindi text, nothing else."""

    try:
        body = _json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1024,
            "messages": [{"role": "user", "content": prompt}],
        })
        model_id = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
        response = bedrock_client.invoke_model(
            modelId=model_id,
            body=body,
            contentType="application/json",
            accept="application/json",
        )
        result = _json.loads(response["body"].read())
        text = result["content"][0]["text"].strip()
        if text:
            return text
    except Exception as e:
        print(f"⚠️  Bedrock generation failed, using fallback: {e}")

    # ── Fallback: structured template using actual patient data ────────────────
    parts = [f"नमस्ते, {patient_name} जी।"]
    parts.append("मैं आपकी सेहत के बारे में कुछ ज़रूरी जानकारी देना चाहता हूं।")
    if conditions:
        parts.append(f"आपको {', '.join(conditions)} की समस्या है।")
        parts.append("डॉक्टर ने आपके लिए दवाइयाँ लिखी हैं। उन्हें नियमित रूप से लें।")
    if medications:
        parts.append(f"आपकी दवाइयाँ हैं: {', '.join(medications)}। इन्हें डॉक्टर के निर्देश अनुसार लें।")
    if benefits_list:
        parts.append(
            f"आयुष्मान भारत योजना के तहत आपको {len(benefits_list)} सरकारी सुविधाएं मिल सकती हैं। "
            "आधार कार्ड लेकर नज़दीकी सूचीबद्ध अस्पताल जाएं। इलाज मुफ़्त होगा।"
        )
    parts.append("स्वस्थ रहें और अपनी आशा दीदी से संपर्क करते रहें। धन्यवाद।")
    return " ".join(parts)




# ── Voice ─────────────────────────────────────────────────────────────────────

@app.post("/voice/generate")
async def generate_voice(request: dict):
    patient_id = request.get("patientId", "")
    language = request.get("language", "hi")

    if not voice_service:
        raise HTTPException(status_code=503, detail="Voice service not available")

    case = db.get_case(patient_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    docs = db.get_documents_for_patient(patient_id)
    patient_name = case.get("patientName") or patient_id

    # Load patient demographics for personalization
    patient = db.get_patient(patient_id) or {}
    patient_age = patient.get("age", 0)
    patient_gender = patient.get("gender", "")
    patient_village = patient.get("village") or patient.get("location") or ""
    patient_occupation = patient.get("occupation", "")

    # Collect conditions, medications, benefits, and dosages from all documents
    conditions, medications, benefits_list = [], [], []
    dosage_map: dict = {}  # medication_name_lower → "amount frequency" string
    for doc in docs:
        entities = doc.get("clinicalEntities", {})
        for d in entities.get("diagnoses", []):
            nm = d.get("name", "")
            if nm and nm not in conditions:
                conditions.append(nm)
        for m in entities.get("medications", []):
            nm = m.get("name", "")
            if nm and nm not in medications:
                medications.append(nm)
        for d in entities.get("dosages", []):
            med = (d.get("medication") or "").strip()
            if med and med.lower() not in dosage_map:
                amount = d.get("amount", "")
                frequency = d.get("frequency", "")
                dosage_str = " ".join(filter(None, [amount, frequency])).strip()
                if dosage_str:
                    dosage_map[med.lower()] = dosage_str
        for b in doc.get("benefits", {}).get("directMatches", []):
            nm = b.get("name") or b.get("packageName", "")
            if nm and nm not in benefits_list:
                benefits_list.append(nm)

    text = _generate_hindi_explanation_bedrock(
        patient_name=patient_name,
        conditions=conditions,
        medications=medications,
        benefits_list=benefits_list,
        patient_age=patient_age,
        patient_gender=patient_gender,
        patient_village=patient_village,
        patient_occupation=patient_occupation,
        dosages=dosage_map,
    )

    audio = voice_service.synthesize_speech(text=text, language=language)

    return {
        "success": True,
        "audioUrl": audio.audio_url,
        "language": audio.language,
        "duration": audio.duration_seconds,
        "text": text,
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
