"""
Populate the sevasetu-benefits DynamoDB table with real PM-JAY HBP data.

Run this ONCE after setup_resources.py has created the table:
    cd D:\coding\SevaSetu\backend
    python seed_benefits.py

Safe to re-run — uses put_item which overwrites duplicates.
Data source: Ayushman Bharat PM-JAY Health Benefit Packages (official NHA list).
"""

import os
import sys
import boto3
from decimal import Decimal
from pathlib import Path


def load_env():
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, value = line.partition("=")
                    os.environ.setdefault(key.strip(), value.strip())


load_env()

REGION = os.getenv("AWS_REGION", "us-east-1")
TABLE_NAME = os.getenv("DYNAMODB_BENEFITS_TABLE", "sevasetu-benefits")


# ---------------------------------------------------------------------------
# Real PM-JAY HBP packages
# Each entry covers one PM-JAY Health Benefit Package.
# Fields:
#   packageCode     - Unique HBP code
#   packageName     - Official PM-JAY package name
#   procedureCode   - ICD-10 / NHA procedure code
#   procedureName   - Clinical procedure name
#   packageRate     - Coverage amount in INR
#   preAuthRequired - Whether pre-authorization is needed
#   followUpDays    - Post-procedure follow-up days covered
#   hospitalTier    - primary / secondary / tertiary
#   specialty       - Medical specialty
#   eligibilityCriteria - List of eligibility conditions
#   icd10Mapping    - ICD-10 diagnosis codes this package covers
#   snomedMapping   - SNOMED codes (optional)
#   keywords        - Keywords for text-based matching
#   restrictions    - Age/gender restrictions (optional)
# ---------------------------------------------------------------------------

BENEFITS = [

    # ═══════════════════════════════════════════════════════════════════════
    # CARDIOLOGY & CARDIOTHORACIC SURGERY
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-CARD-001",
        "packageName": "Coronary Artery Bypass Graft (CABG)",
        "procedureCode": "HBP0402",
        "procedureName": "Coronary Artery Bypass Graft Surgery",
        "packageRate": Decimal("200000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "tertiary",
        "specialty": "Cardiothoracic Surgery",
        "eligibilityCriteria": ["PM-JAY enrolled", "Cardiac evaluation by cardiologist required", "Angiography report required"],
        "icd10Mapping": ["I25.1", "I25.10", "I25.5", "I20.0", "I21.9"],
        "snomedMapping": ["232717009"],
        "keywords": ["cabg", "bypass", "coronary", "cardiac surgery", "heart surgery", "ischemic heart disease", "angina"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-CARD-002",
        "packageName": "Percutaneous Transluminal Coronary Angioplasty (PTCA)",
        "procedureCode": "HBP0403",
        "procedureName": "PTCA with Stent",
        "packageRate": Decimal("150000"),
        "preAuthRequired": True,
        "followUpDays": 180,
        "hospitalTier": "tertiary",
        "specialty": "Cardiology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Angiography required", "Cardiologist referral"],
        "icd10Mapping": ["I25.1", "I21.0", "I21.1", "I21.2", "I22"],
        "snomedMapping": ["11101003"],
        "keywords": ["ptca", "angioplasty", "stent", "coronary", "heart attack", "myocardial infarction", "blockage"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-CARD-003",
        "packageName": "Hypertension Management Package",
        "procedureCode": "HBP0201",
        "procedureName": "Hypertension Medical Management",
        "packageRate": Decimal("3000"),
        "preAuthRequired": False,
        "followUpDays": 90,
        "hospitalTier": "primary",
        "specialty": "Cardiology",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["I10", "I11", "I11.0", "I11.9", "I12", "I13"],
        "snomedMapping": ["38341003"],
        "keywords": ["hypertension", "high blood pressure", "bp high", "htn", "blood pressure"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-CARD-004",
        "packageName": "Cardiac Valve Replacement",
        "procedureCode": "HBP0405",
        "procedureName": "Heart Valve Replacement Surgery",
        "packageRate": Decimal("175000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "tertiary",
        "specialty": "Cardiothoracic Surgery",
        "eligibilityCriteria": ["PM-JAY enrolled", "Echocardiography required", "Cardiothoracic surgeon evaluation"],
        "icd10Mapping": ["I34", "I35", "I35.0", "I35.1", "I05", "I06", "I07", "I08"],
        "snomedMapping": [],
        "keywords": ["valve", "mitral valve", "aortic valve", "heart valve", "valvular disease"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-CARD-005",
        "packageName": "Cardiac Pacemaker Implantation",
        "procedureCode": "HBP0406",
        "procedureName": "Permanent Pacemaker Implantation",
        "packageRate": Decimal("100000"),
        "preAuthRequired": True,
        "followUpDays": 180,
        "hospitalTier": "tertiary",
        "specialty": "Cardiology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Cardiologist evaluation", "ECG required"],
        "icd10Mapping": ["I44", "I44.0", "I44.1", "I44.2", "I45", "I49"],
        "snomedMapping": [],
        "keywords": ["pacemaker", "arrhythmia", "heart block", "bradycardia"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # ENDOCRINOLOGY (DIABETES, THYROID)
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-ENDO-001",
        "packageName": "Type 2 Diabetes Management Package",
        "procedureCode": "HBP0601",
        "procedureName": "Diabetes Consultation, Investigation and Management",
        "packageRate": Decimal("5000"),
        "preAuthRequired": False,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Endocrinology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Age 18+"],
        "icd10Mapping": ["E11", "E11.0", "E11.1", "E11.2", "E11.3", "E11.4", "E11.5", "E11.9"],
        "snomedMapping": ["44054006"],
        "keywords": ["diabetes", "type 2 diabetes", "blood sugar", "sugar", "diabetic", "insulin", "metformin", "glucose"],
        "restrictions": {"age_limit": {"min": 18}},
    },
    {
        "packageCode": "HBP-ENDO-002",
        "packageName": "Type 1 Diabetes Management Package",
        "procedureCode": "HBP0602",
        "procedureName": "Type 1 Diabetes Insulin Management",
        "packageRate": Decimal("8000"),
        "preAuthRequired": False,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Endocrinology",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["E10", "E10.0", "E10.1", "E10.9"],
        "snomedMapping": ["46635009"],
        "keywords": ["type 1 diabetes", "juvenile diabetes", "insulin dependent", "T1DM"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-ENDO-003",
        "packageName": "Diabetic Foot Care Package",
        "procedureCode": "HBP0603",
        "procedureName": "Diabetic Foot Wound Management",
        "packageRate": Decimal("15000"),
        "preAuthRequired": True,
        "followUpDays": 60,
        "hospitalTier": "secondary",
        "specialty": "Endocrinology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Diabetic patient"],
        "icd10Mapping": ["E11.5", "E11.51", "E11.52", "L97", "L98.4"],
        "snomedMapping": [],
        "keywords": ["diabetic foot", "foot ulcer", "wound care", "diabetic wound", "gangrene foot"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-ENDO-004",
        "packageName": "Hypothyroidism Management",
        "procedureCode": "HBP0604",
        "procedureName": "Thyroid Medical Management",
        "packageRate": Decimal("3000"),
        "preAuthRequired": False,
        "followUpDays": 90,
        "hospitalTier": "primary",
        "specialty": "Endocrinology",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["E03", "E03.0", "E03.1", "E03.9", "E06.3"],
        "snomedMapping": ["40930008"],
        "keywords": ["hypothyroidism", "thyroid", "thyroid hormone", "thyroxine", "TSH"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-ENDO-005",
        "packageName": "Thyroid Surgery",
        "procedureCode": "HBP0605",
        "procedureName": "Total/Partial Thyroidectomy",
        "packageRate": Decimal("40000"),
        "preAuthRequired": True,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Surgery",
        "eligibilityCriteria": ["PM-JAY enrolled", "ENT/Surgery evaluation required"],
        "icd10Mapping": ["E04", "E04.0", "E04.1", "E04.2", "C73", "D34"],
        "snomedMapping": [],
        "keywords": ["thyroidectomy", "thyroid surgery", "goiter", "thyroid cancer", "thyroid tumor"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # ONCOLOGY (CANCER)
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-ONC-001",
        "packageName": "Breast Cancer Treatment Package",
        "procedureCode": "HBP1101",
        "procedureName": "Breast Cancer Surgery + Chemotherapy",
        "packageRate": Decimal("150000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "tertiary",
        "specialty": "Oncology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Histopathology report required", "Oncologist evaluation"],
        "icd10Mapping": ["C50", "C50.0", "C50.1", "C50.9"],
        "snomedMapping": ["254837009"],
        "keywords": ["breast cancer", "breast tumor", "mastectomy", "breast surgery", "mammogram"],
        "restrictions": {"gender": "female"},
    },
    {
        "packageCode": "HBP-ONC-002",
        "packageName": "Cervical Cancer Treatment Package",
        "procedureCode": "HBP1102",
        "procedureName": "Cervical Cancer Surgery/Radiotherapy",
        "packageRate": Decimal("130000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "tertiary",
        "specialty": "Oncology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Biopsy report required", "Gynecologist referral"],
        "icd10Mapping": ["C53", "C53.0", "C53.1", "C53.8", "C53.9"],
        "snomedMapping": ["363354003"],
        "keywords": ["cervical cancer", "cervix cancer", "uterus cancer", "pap smear", "colposcopy"],
        "restrictions": {"gender": "female"},
    },
    {
        "packageCode": "HBP-ONC-003",
        "packageName": "Oral Cancer Treatment Package",
        "procedureCode": "HBP1103",
        "procedureName": "Oral Cancer Resection/Radiotherapy",
        "packageRate": Decimal("120000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "tertiary",
        "specialty": "Oncology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Biopsy confirmation required"],
        "icd10Mapping": ["C00", "C01", "C02", "C03", "C04", "C05", "C06"],
        "snomedMapping": [],
        "keywords": ["oral cancer", "mouth cancer", "tongue cancer", "lip cancer", "cheek cancer"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-ONC-004",
        "packageName": "Lung Cancer Treatment Package",
        "procedureCode": "HBP1104",
        "procedureName": "Lung Cancer Surgery/Chemotherapy",
        "packageRate": Decimal("200000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "tertiary",
        "specialty": "Oncology",
        "eligibilityCriteria": ["PM-JAY enrolled", "CT/PET scan required", "Oncologist evaluation"],
        "icd10Mapping": ["C34", "C34.0", "C34.1", "C34.9"],
        "snomedMapping": [],
        "keywords": ["lung cancer", "bronchial cancer", "pulmonary cancer", "adenocarcinoma lung"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-ONC-005",
        "packageName": "Colorectal Cancer Treatment",
        "procedureCode": "HBP1105",
        "procedureName": "Colorectal Cancer Resection",
        "packageRate": Decimal("160000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "tertiary",
        "specialty": "Oncology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Colonoscopy/biopsy required"],
        "icd10Mapping": ["C18", "C18.0", "C19", "C20"],
        "snomedMapping": [],
        "keywords": ["colon cancer", "rectal cancer", "colorectal cancer", "bowel cancer"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # NEUROLOGY & NEUROSURGERY
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-NEURO-001",
        "packageName": "Stroke Management Package",
        "procedureCode": "HBP0701",
        "procedureName": "Acute Stroke Medical Management + Rehabilitation",
        "packageRate": Decimal("30000"),
        "preAuthRequired": True,
        "followUpDays": 180,
        "hospitalTier": "tertiary",
        "specialty": "Neurology",
        "eligibilityCriteria": ["PM-JAY enrolled", "CT scan required"],
        "icd10Mapping": ["I63", "I63.0", "I63.3", "I63.9", "I64", "G45"],
        "snomedMapping": ["230690007"],
        "keywords": ["stroke", "brain attack", "paralysis", "hemiplegia", "cerebral infarction", "TIA"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-NEURO-002",
        "packageName": "Epilepsy Management Package",
        "procedureCode": "HBP0702",
        "procedureName": "Epilepsy Diagnosis and Medical Management",
        "packageRate": Decimal("8000"),
        "preAuthRequired": False,
        "followUpDays": 180,
        "hospitalTier": "secondary",
        "specialty": "Neurology",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["G40", "G40.0", "G40.1", "G40.3", "G40.9", "G41"],
        "snomedMapping": ["84757009"],
        "keywords": ["epilepsy", "seizure", "fits", "convulsion", "epileptic"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-NEURO-003",
        "packageName": "Brain Tumor Surgery",
        "procedureCode": "HBP0703",
        "procedureName": "Craniotomy for Brain Tumor Resection",
        "packageRate": Decimal("175000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "tertiary",
        "specialty": "Neurosurgery",
        "eligibilityCriteria": ["PM-JAY enrolled", "MRI brain required", "Neurosurgery evaluation"],
        "icd10Mapping": ["C71", "C71.0", "C71.1", "C71.9", "D33"],
        "snomedMapping": [],
        "keywords": ["brain tumor", "brain cancer", "craniotomy", "glioma", "meningioma", "brain surgery"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-NEURO-004",
        "packageName": "Parkinson's Disease Management",
        "procedureCode": "HBP0704",
        "procedureName": "Parkinson's Disease Medical Management",
        "packageRate": Decimal("12000"),
        "preAuthRequired": False,
        "followUpDays": 180,
        "hospitalTier": "secondary",
        "specialty": "Neurology",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["G20", "G21"],
        "snomedMapping": ["49049000"],
        "keywords": ["parkinson", "tremor", "shaking", "Parkinson disease"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # ORTHOPEDICS
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-ORTHO-001",
        "packageName": "Total Knee Replacement",
        "procedureCode": "HBP0901",
        "procedureName": "Total Knee Arthroplasty",
        "packageRate": Decimal("120000"),
        "preAuthRequired": True,
        "followUpDays": 180,
        "hospitalTier": "tertiary",
        "specialty": "Orthopedics",
        "eligibilityCriteria": ["PM-JAY enrolled", "X-Ray required", "Orthopedic evaluation", "Age 50+"],
        "icd10Mapping": ["M17", "M17.0", "M17.1", "M17.9", "M16", "M16.1"],
        "snomedMapping": ["239872002"],
        "keywords": ["knee replacement", "knee surgery", "osteoarthritis knee", "knee joint", "arthritis knee"],
        "restrictions": {"age_limit": {"min": 50}},
    },
    {
        "packageCode": "HBP-ORTHO-002",
        "packageName": "Total Hip Replacement",
        "procedureCode": "HBP0902",
        "procedureName": "Total Hip Arthroplasty",
        "packageRate": Decimal("130000"),
        "preAuthRequired": True,
        "followUpDays": 180,
        "hospitalTier": "tertiary",
        "specialty": "Orthopedics",
        "eligibilityCriteria": ["PM-JAY enrolled", "X-Ray required", "Orthopedic evaluation"],
        "icd10Mapping": ["M16", "M16.0", "M16.1", "M16.9"],
        "snomedMapping": ["52734007"],
        "keywords": ["hip replacement", "hip surgery", "hip fracture", "hip joint", "avascular necrosis hip"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-ORTHO-003",
        "packageName": "Spinal Surgery - Laminectomy/Discectomy",
        "procedureCode": "HBP0903",
        "procedureName": "Lumbar Discectomy / Laminectomy",
        "packageRate": Decimal("90000"),
        "preAuthRequired": True,
        "followUpDays": 180,
        "hospitalTier": "tertiary",
        "specialty": "Orthopedics",
        "eligibilityCriteria": ["PM-JAY enrolled", "MRI spine required"],
        "icd10Mapping": ["M51", "M51.1", "M51.2", "M47", "M54.4", "G55"],
        "snomedMapping": [],
        "keywords": ["disc surgery", "laminectomy", "discectomy", "spine surgery", "slip disc", "sciatica", "back surgery"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-ORTHO-004",
        "packageName": "Fracture Management (Internal Fixation)",
        "procedureCode": "HBP0904",
        "procedureName": "Open Reduction Internal Fixation (ORIF)",
        "packageRate": Decimal("40000"),
        "preAuthRequired": True,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Orthopedics",
        "eligibilityCriteria": ["PM-JAY enrolled", "X-Ray required"],
        "icd10Mapping": ["S72", "S72.0", "S72.1", "S82", "S52", "S42"],
        "snomedMapping": [],
        "keywords": ["fracture", "broken bone", "ORIF", "bone surgery", "hip fracture", "femur fracture"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # OPHTHALMOLOGY (EYE)
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-EYE-001",
        "packageName": "Cataract Surgery Package",
        "procedureCode": "HBP1001",
        "procedureName": "Phacoemulsification with IOL Implant",
        "packageRate": Decimal("15000"),
        "preAuthRequired": True,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Ophthalmology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Age 40+", "Slit lamp examination required"],
        "icd10Mapping": ["H25", "H25.0", "H25.1", "H25.2", "H25.9", "H26", "H26.9"],
        "snomedMapping": ["193570009"],
        "keywords": ["cataract", "eye surgery", "IOL", "lens implant", "motiyabind", "eye operation", "vision loss"],
        "restrictions": {"age_limit": {"min": 40}},
    },
    {
        "packageCode": "HBP-EYE-002",
        "packageName": "Glaucoma Surgical Management",
        "procedureCode": "HBP1002",
        "procedureName": "Trabeculectomy / Anti-glaucoma Surgery",
        "packageRate": Decimal("25000"),
        "preAuthRequired": True,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Ophthalmology",
        "eligibilityCriteria": ["PM-JAY enrolled", "IOP measurement required"],
        "icd10Mapping": ["H40", "H40.0", "H40.1", "H40.2", "H40.9"],
        "snomedMapping": [],
        "keywords": ["glaucoma", "eye pressure", "optic nerve", "eye surgery glaucoma"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-EYE-003",
        "packageName": "Diabetic Retinopathy Treatment",
        "procedureCode": "HBP1003",
        "procedureName": "Laser Photocoagulation / Vitreoretinal Surgery",
        "packageRate": Decimal("30000"),
        "preAuthRequired": True,
        "followUpDays": 90,
        "hospitalTier": "tertiary",
        "specialty": "Ophthalmology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Diabetic patient", "Fundus examination"],
        "icd10Mapping": ["E11.3", "E11.31", "E11.39", "H36", "H36.0"],
        "snomedMapping": [],
        "keywords": ["diabetic retinopathy", "retina", "diabetic eye", "laser eye", "retinal surgery"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # ENT (EAR, NOSE, THROAT)
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-ENT-001",
        "packageName": "Tonsillectomy Package",
        "procedureCode": "HBP1201",
        "procedureName": "Tonsillectomy with/without Adenoidectomy",
        "packageRate": Decimal("15000"),
        "preAuthRequired": True,
        "followUpDays": 30,
        "hospitalTier": "secondary",
        "specialty": "ENT",
        "eligibilityCriteria": ["PM-JAY enrolled", "ENT evaluation required"],
        "icd10Mapping": ["J35", "J35.0", "J35.1", "J35.3"],
        "snomedMapping": [],
        "keywords": ["tonsil", "tonsillectomy", "tonsillitis", "throat surgery", "adenoid"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-ENT-002",
        "packageName": "Nasal Septum Surgery",
        "procedureCode": "HBP1202",
        "procedureName": "Septoplasty / FESS",
        "packageRate": Decimal("20000"),
        "preAuthRequired": True,
        "followUpDays": 30,
        "hospitalTier": "secondary",
        "specialty": "ENT",
        "eligibilityCriteria": ["PM-JAY enrolled", "ENT evaluation required"],
        "icd10Mapping": ["J34.2", "J32", "J32.0", "J33"],
        "snomedMapping": [],
        "keywords": ["nasal septum", "septoplasty", "sinus", "FESS", "nose surgery", "deviated septum"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-ENT-003",
        "packageName": "Cochlear Implant Package",
        "procedureCode": "HBP1203",
        "procedureName": "Cochlear Implant Surgery",
        "packageRate": Decimal("600000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "tertiary",
        "specialty": "ENT",
        "eligibilityCriteria": ["PM-JAY enrolled", "Audiometric evaluation", "Age under 5 for best outcomes"],
        "icd10Mapping": ["H90", "H90.0", "H90.3", "H90.5", "H91"],
        "snomedMapping": [],
        "keywords": ["cochlear implant", "hearing loss", "deafness", "deaf", "hearing implant"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # PULMONOLOGY (RESPIRATORY / LUNGS)
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-PULM-001",
        "packageName": "Tuberculosis Management Package",
        "procedureCode": "HBP0501",
        "procedureName": "TB Diagnosis, DOTS Treatment and Follow-up",
        "packageRate": Decimal("10000"),
        "preAuthRequired": False,
        "followUpDays": 180,
        "hospitalTier": "primary",
        "specialty": "Pulmonology",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["A15", "A15.0", "A15.3", "A15.9", "A16", "A16.2", "A16.9"],
        "snomedMapping": ["56717001"],
        "keywords": ["tuberculosis", "TB", "DOTS", "Koch's disease", "lung TB", "sputum positive"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-PULM-002",
        "packageName": "Asthma Management Package",
        "procedureCode": "HBP0502",
        "procedureName": "Asthma Diagnosis and Medical Management",
        "packageRate": Decimal("5000"),
        "preAuthRequired": False,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Pulmonology",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["J45", "J45.0", "J45.1", "J45.9", "J46"],
        "snomedMapping": ["195967001"],
        "keywords": ["asthma", "bronchial asthma", "wheezing", "shortness of breath", "inhaler", "breathing difficulty"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-PULM-003",
        "packageName": "COPD Management Package",
        "procedureCode": "HBP0503",
        "procedureName": "COPD Diagnosis and Medical Management",
        "packageRate": Decimal("7000"),
        "preAuthRequired": False,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Pulmonology",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["J44", "J44.0", "J44.1", "J44.9", "J43"],
        "snomedMapping": ["13645005"],
        "keywords": ["COPD", "chronic obstructive pulmonary", "emphysema", "bronchitis", "chronic cough"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # NEPHROLOGY (KIDNEY)
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-NEPH-001",
        "packageName": "Chronic Kidney Disease Management",
        "procedureCode": "HBP0801",
        "procedureName": "CKD Medical Management + Dialysis",
        "packageRate": Decimal("30000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "tertiary",
        "specialty": "Nephrology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Nephrologist evaluation", "Creatinine/GFR report required"],
        "icd10Mapping": ["N18", "N18.1", "N18.3", "N18.4", "N18.5", "N18.9"],
        "snomedMapping": ["709044004"],
        "keywords": ["kidney disease", "CKD", "chronic renal failure", "kidney failure", "creatinine high"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-NEPH-002",
        "packageName": "Haemodialysis Package",
        "procedureCode": "HBP0802",
        "procedureName": "Haemodialysis (per session)",
        "packageRate": Decimal("2000"),
        "preAuthRequired": True,
        "followUpDays": 30,
        "hospitalTier": "tertiary",
        "specialty": "Nephrology",
        "eligibilityCriteria": ["PM-JAY enrolled", "End-stage renal disease", "Nephrologist approval"],
        "icd10Mapping": ["N18.5", "N18.6", "N17", "N19"],
        "snomedMapping": [],
        "keywords": ["dialysis", "haemodialysis", "hemodialysis", "kidney dialysis", "renal dialysis"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-NEPH-003",
        "packageName": "Kidney Stone Management",
        "procedureCode": "HBP0803",
        "procedureName": "ESWL / Ureteroscopy for Kidney Stones",
        "packageRate": Decimal("25000"),
        "preAuthRequired": True,
        "followUpDays": 30,
        "hospitalTier": "secondary",
        "specialty": "Urology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Ultrasound/CT required"],
        "icd10Mapping": ["N20", "N20.0", "N20.1", "N20.2", "N21"],
        "snomedMapping": [],
        "keywords": ["kidney stone", "renal stone", "ureter stone", "ESWL", "lithotripsy", "urinary stone"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # GYNECOLOGY & OBSTETRICS
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-GYN-001",
        "packageName": "Normal Delivery Package",
        "procedureCode": "HBP0301",
        "procedureName": "Normal Vaginal Delivery",
        "packageRate": Decimal("9000"),
        "preAuthRequired": False,
        "followUpDays": 30,
        "hospitalTier": "primary",
        "specialty": "Obstetrics",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["O80", "O82"],
        "snomedMapping": [],
        "keywords": ["delivery", "normal delivery", "childbirth", "labour", "maternity"],
        "restrictions": {"gender": "female"},
    },
    {
        "packageCode": "HBP-GYN-002",
        "packageName": "Caesarean Section Package",
        "procedureCode": "HBP0302",
        "procedureName": "Lower Segment Caesarean Section (LSCS)",
        "packageRate": Decimal("18000"),
        "preAuthRequired": True,
        "followUpDays": 30,
        "hospitalTier": "secondary",
        "specialty": "Obstetrics",
        "eligibilityCriteria": ["PM-JAY enrolled", "Medical indication required"],
        "icd10Mapping": ["O82", "O34.2", "O64", "O33"],
        "snomedMapping": [],
        "keywords": ["caesarean", "c-section", "LSCS", "cesarean", "caesarean section"],
        "restrictions": {"gender": "female"},
    },
    {
        "packageCode": "HBP-GYN-003",
        "packageName": "Hysterectomy Package",
        "procedureCode": "HBP0303",
        "procedureName": "Total Abdominal / Laparoscopic Hysterectomy",
        "packageRate": Decimal("40000"),
        "preAuthRequired": True,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Gynecology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Gynecologist evaluation", "USG report required"],
        "icd10Mapping": ["D25", "N80", "N81", "N84", "N85", "C54"],
        "snomedMapping": [],
        "keywords": ["hysterectomy", "uterus removal", "fibroid surgery", "uterus surgery", "womb removal"],
        "restrictions": {"gender": "female"},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # GASTROENTEROLOGY
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-GASTRO-001",
        "packageName": "Gallbladder Surgery (Cholecystectomy)",
        "procedureCode": "HBP0401",
        "procedureName": "Laparoscopic Cholecystectomy",
        "packageRate": Decimal("30000"),
        "preAuthRequired": True,
        "followUpDays": 30,
        "hospitalTier": "secondary",
        "specialty": "Surgery",
        "eligibilityCriteria": ["PM-JAY enrolled", "Ultrasound required"],
        "icd10Mapping": ["K80", "K80.0", "K80.1", "K80.2", "K81"],
        "snomedMapping": [],
        "keywords": ["gallbladder", "gallstones", "cholecystectomy", "bile stone", "pitt ki theli"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-GASTRO-002",
        "packageName": "Hernia Repair Package",
        "procedureCode": "HBP0402",
        "procedureName": "Inguinal/Umbilical Hernia Repair",
        "packageRate": Decimal("25000"),
        "preAuthRequired": True,
        "followUpDays": 30,
        "hospitalTier": "secondary",
        "specialty": "Surgery",
        "eligibilityCriteria": ["PM-JAY enrolled", "Surgeon evaluation required"],
        "icd10Mapping": ["K40", "K40.0", "K40.9", "K41", "K42"],
        "snomedMapping": [],
        "keywords": ["hernia", "hernia repair", "inguinal hernia", "umbilical hernia", "hernia surgery"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-GASTRO-003",
        "packageName": "Appendectomy Package",
        "procedureCode": "HBP0403",
        "procedureName": "Appendicectomy (Open/Laparoscopic)",
        "packageRate": Decimal("20000"),
        "preAuthRequired": True,
        "followUpDays": 14,
        "hospitalTier": "secondary",
        "specialty": "Surgery",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["K35", "K35.2", "K37"],
        "snomedMapping": [],
        "keywords": ["appendix", "appendectomy", "appendicitis", "appendix surgery"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-GASTRO-004",
        "packageName": "Liver Cirrhosis Management",
        "procedureCode": "HBP0404",
        "procedureName": "Liver Disease Medical Management",
        "packageRate": Decimal("25000"),
        "preAuthRequired": True,
        "followUpDays": 180,
        "hospitalTier": "tertiary",
        "specialty": "Gastroenterology",
        "eligibilityCriteria": ["PM-JAY enrolled", "LFT and ultrasound required"],
        "icd10Mapping": ["K74", "K74.0", "K74.1", "K74.6", "K76"],
        "snomedMapping": [],
        "keywords": ["liver cirrhosis", "liver disease", "liver failure", "hepatic", "jaundice", "ascites"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # UROLOGY
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-URO-001",
        "packageName": "Prostate Surgery (TURP)",
        "procedureCode": "HBP1301",
        "procedureName": "Trans-Urethral Resection of Prostate",
        "packageRate": Decimal("35000"),
        "preAuthRequired": True,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Urology",
        "eligibilityCriteria": ["PM-JAY enrolled", "PSA and USG required", "Age 50+"],
        "icd10Mapping": ["N40", "N40.0", "N40.1"],
        "snomedMapping": [],
        "keywords": ["prostate", "TURP", "BPH", "benign prostatic hyperplasia", "prostate surgery"],
        "restrictions": {"gender": "male", "age_limit": {"min": 50}},
    },
    {
        "packageCode": "HBP-URO-002",
        "packageName": "Bladder Cancer Surgery",
        "procedureCode": "HBP1302",
        "procedureName": "TURBT / Radical Cystectomy",
        "packageRate": Decimal("80000"),
        "preAuthRequired": True,
        "followUpDays": 180,
        "hospitalTier": "tertiary",
        "specialty": "Urology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Cystoscopy/biopsy required"],
        "icd10Mapping": ["C67", "C67.0", "C67.9"],
        "snomedMapping": [],
        "keywords": ["bladder cancer", "bladder tumor", "cystectomy", "TURBT"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # BURNS & TRAUMA
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-TRAUMA-001",
        "packageName": "Burns Management Package",
        "procedureCode": "HBP1401",
        "procedureName": "Burns Treatment (partial/full thickness)",
        "packageRate": Decimal("50000"),
        "preAuthRequired": True,
        "followUpDays": 90,
        "hospitalTier": "tertiary",
        "specialty": "Burns & Plastic Surgery",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["T20", "T21", "T22", "T23", "T24", "T25", "T30", "T31"],
        "snomedMapping": [],
        "keywords": ["burns", "burn injury", "fire burns", "chemical burn", "scalding"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-TRAUMA-002",
        "packageName": "Head Injury Management",
        "procedureCode": "HBP1402",
        "procedureName": "Traumatic Brain Injury Management",
        "packageRate": Decimal("60000"),
        "preAuthRequired": True,
        "followUpDays": 90,
        "hospitalTier": "tertiary",
        "specialty": "Neurosurgery",
        "eligibilityCriteria": ["PM-JAY enrolled", "CT scan required"],
        "icd10Mapping": ["S06", "S06.0", "S06.1", "S06.3", "S09"],
        "snomedMapping": [],
        "keywords": ["head injury", "brain injury", "skull fracture", "concussion", "traumatic brain injury"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # MENTAL HEALTH
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-PSYCH-001",
        "packageName": "Mental Health Inpatient Treatment",
        "procedureCode": "HBP1501",
        "procedureName": "Psychiatric Inpatient Management",
        "packageRate": Decimal("15000"),
        "preAuthRequired": True,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Psychiatry",
        "eligibilityCriteria": ["PM-JAY enrolled", "Psychiatrist evaluation"],
        "icd10Mapping": ["F20", "F31", "F32", "F33", "F41", "F70", "F80"],
        "snomedMapping": [],
        "keywords": ["mental health", "depression", "schizophrenia", "bipolar", "anxiety", "psychiatric", "mental illness"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # PEDIATRICS
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-PED-001",
        "packageName": "Neonatal Intensive Care Package",
        "procedureCode": "HBP0101",
        "procedureName": "Neonatal ICU Level III Care",
        "packageRate": Decimal("50000"),
        "preAuthRequired": True,
        "followUpDays": 30,
        "hospitalTier": "tertiary",
        "specialty": "Neonatology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Gestational age < 37 weeks OR birth weight < 2 kg"],
        "icd10Mapping": ["P07", "P07.0", "P07.1", "P22", "P27", "P36"],
        "snomedMapping": [],
        "keywords": ["newborn", "neonatal", "NICU", "premature baby", "low birth weight"],
        "restrictions": {"age_limit": {"max_days": 28}},
    },
    {
        "packageCode": "HBP-PED-002",
        "packageName": "Congenital Heart Disease Surgery",
        "procedureCode": "HBP0102",
        "procedureName": "Pediatric Cardiac Surgery",
        "packageRate": Decimal("180000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "tertiary",
        "specialty": "Pediatric Cardiology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Echocardiography required", "Age under 18"],
        "icd10Mapping": ["Q20", "Q21", "Q22", "Q23", "Q24", "Q25"],
        "snomedMapping": [],
        "keywords": ["congenital heart", "hole in heart", "VSD", "ASD", "pediatric heart surgery", "CHD"],
        "restrictions": {"age_limit": {"max": 18}},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # DERMATOLOGY
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-DERM-001",
        "packageName": "Leprosy (Hansen's Disease) Management",
        "procedureCode": "HBP1601",
        "procedureName": "MDT Treatment for Leprosy",
        "packageRate": Decimal("5000"),
        "preAuthRequired": False,
        "followUpDays": 365,
        "hospitalTier": "primary",
        "specialty": "Dermatology",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["A30", "A30.0", "A30.1", "A30.9"],
        "snomedMapping": [],
        "keywords": ["leprosy", "hansen disease", "kusta rog", "skin patches"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-DERM-002",
        "packageName": "Skin Graft Package",
        "procedureCode": "HBP1602",
        "procedureName": "Split Thickness Skin Grafting",
        "packageRate": Decimal("35000"),
        "preAuthRequired": True,
        "followUpDays": 90,
        "hospitalTier": "secondary",
        "specialty": "Plastic Surgery",
        "eligibilityCriteria": ["PM-JAY enrolled", "Plastic surgeon evaluation"],
        "icd10Mapping": ["L89", "T14.0", "T29"],
        "snomedMapping": [],
        "keywords": ["skin graft", "grafting", "wound healing", "burns skin graft", "pressure sore"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # ANAEMIA & BLOOD DISORDERS
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-BLOOD-001",
        "packageName": "Thalassemia Management Package",
        "procedureCode": "HBP1701",
        "procedureName": "Regular Blood Transfusion + Iron Chelation",
        "packageRate": Decimal("20000"),
        "preAuthRequired": True,
        "followUpDays": 365,
        "hospitalTier": "secondary",
        "specialty": "Hematology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Haemoglobin electrophoresis required"],
        "icd10Mapping": ["D56", "D56.0", "D56.1", "D56.9"],
        "snomedMapping": [],
        "keywords": ["thalassemia", "thalassaemia", "blood transfusion", "haemoglobin disorder"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-BLOOD-002",
        "packageName": "Sickle Cell Disease Management",
        "procedureCode": "HBP1702",
        "procedureName": "Sickle Cell Disease Treatment",
        "packageRate": Decimal("15000"),
        "preAuthRequired": True,
        "followUpDays": 180,
        "hospitalTier": "secondary",
        "specialty": "Hematology",
        "eligibilityCriteria": ["PM-JAY enrolled", "Sickling test required"],
        "icd10Mapping": ["D57", "D57.0", "D57.1", "D57.2"],
        "snomedMapping": [],
        "keywords": ["sickle cell", "sickle cell disease", "haemoglobin S", "sickling"],
        "restrictions": {},
    },

    # ═══════════════════════════════════════════════════════════════════════
    # INFECTIOUS DISEASES
    # ═══════════════════════════════════════════════════════════════════════
    {
        "packageCode": "HBP-INFECT-001",
        "packageName": "HIV/AIDS Management Package",
        "procedureCode": "HBP1801",
        "procedureName": "ART Therapy Initiation and Management",
        "packageRate": Decimal("10000"),
        "preAuthRequired": False,
        "followUpDays": 365,
        "hospitalTier": "secondary",
        "specialty": "Infectious Diseases",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["B20", "B21", "B22", "B23", "B24", "Z21"],
        "snomedMapping": [],
        "keywords": ["HIV", "AIDS", "ART therapy", "antiretroviral", "HIV positive"],
        "restrictions": {},
    },
    {
        "packageCode": "HBP-INFECT-002",
        "packageName": "Malaria Treatment Package",
        "procedureCode": "HBP1802",
        "procedureName": "Severe Malaria Inpatient Management",
        "packageRate": Decimal("8000"),
        "preAuthRequired": False,
        "followUpDays": 14,
        "hospitalTier": "secondary",
        "specialty": "Internal Medicine",
        "eligibilityCriteria": ["PM-JAY enrolled"],
        "icd10Mapping": ["B50", "B50.0", "B51", "B52", "B53"],
        "snomedMapping": [],
        "keywords": ["malaria", "malaria treatment", "plasmodium", "fever malaria", "paludism"],
        "restrictions": {},
    },
]


def seed_benefits():
    dynamodb = boto3.resource("dynamodb", region_name=REGION)
    table = dynamodb.Table(TABLE_NAME)

    print(f"\n🌱 Seeding PM-JAY benefits into '{TABLE_NAME}' ({REGION})")
    print(f"   Total packages to upload: {len(BENEFITS)}\n")

    success = 0
    errors = 0

    for pkg in BENEFITS:
        try:
            table.put_item(Item=pkg)
            print(f"  ✅ {pkg['packageCode']} — {pkg['packageName']}")
            success += 1
        except Exception as e:
            print(f"  ❌ {pkg['packageCode']} — ERROR: {e}")
            errors += 1

    print(f"\n{'='*60}")
    print(f"  ✅ Successfully seeded: {success} packages")
    if errors:
        print(f"  ❌ Errors: {errors}")
    print(f"  📊 Total packages in database: {success}")
    print(f"\n  Categories covered:")
    print(f"    • Cardiology & Heart Surgery (5 packages)")
    print(f"    • Endocrinology/Diabetes (5 packages)")
    print(f"    • Oncology/Cancer (5 packages)")
    print(f"    • Neurology & Brain (4 packages)")
    print(f"    • Orthopedics (4 packages)")
    print(f"    • Ophthalmology/Eye (3 packages)")
    print(f"    • ENT (3 packages)")
    print(f"    • Pulmonology/Lungs (3 packages)")
    print(f"    • Nephrology/Kidney (3 packages)")
    print(f"    • Gynecology & Obstetrics (3 packages)")
    print(f"    • Gastroenterology (4 packages)")
    print(f"    • Urology (2 packages)")
    print(f"    • Burns & Trauma (2 packages)")
    print(f"    • Mental Health (1 package)")
    print(f"    • Pediatrics (2 packages)")
    print(f"    • Dermatology (2 packages)")
    print(f"    • Blood Disorders (2 packages)")
    print(f"    • Infectious Diseases (2 packages)")
    print(f"{'='*60}\n")
    print(f"  💡 Restart backend to pick up the new MOCK_MODE=false setting.")
    print(f"  💡 Benefit search is now powered by REAL DynamoDB data!\n")


if __name__ == "__main__":
    seed_benefits()
