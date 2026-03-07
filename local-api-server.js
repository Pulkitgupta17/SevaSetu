/**
 * Local Development API Server
 * Acts as a mock/proxy for the Lambda backend
 * Routes API calls from dashboard to MCP servers
 */

const express = require('express');
const cors = require('cors');
const multer = require('multer');
const axios = require('axios');
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = 8000;

// Create temp directory if it doesn't exist
const tempDir = path.join(__dirname, '.temp-uploads');
if (!fs.existsSync(tempDir)) {
  fs.mkdirSync(tempDir, { recursive: true });
}

// Middleware
app.use(cors({
  origin: ['http://localhost:3000', 'http://localhost:3001', 'http://127.0.0.1:3000', 'http://127.0.0.1:3001'],
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization']
}));
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Multer configuration - SIMPLIFIED
const storage = multer.diskStorage({
  destination: (req, file, cb) => {
    console.log('Multer destination - file:', file.fieldname, file.originalname);
    cb(null, tempDir);
  },
  filename: (req, file, cb) => {
    const uniqueName = `${Date.now()}-${file.originalname}`;
    console.log('Multer filename:', uniqueName);
    cb(null, uniqueName);
  }
});

const upload = multer({
  storage: storage,
  limits: { fileSize: 50 * 1024 * 1024 }, // 50MB
  fileFilter: (req, file, cb) => {
    console.log('Multer fileFilter:', file.fieldname, file.originalname, file.mimetype);
    cb(null, true); // Accept all files for now
  }
});

// ============================================
// MOCK DATA
// ============================================

const mockPatients = [
  {
    id: 'patient-001',
    abhaId: '1234567890123456',
    name: 'Rajesh Kumar',
    age: 45,
    gender: 'male',
    phone: '+91-9876543210',
    village: 'Madhpur, Rajasthan',
    occupation: 'farmer',
    conditions: ['Type 2 Diabetes', 'Hypertension']
  },
  {
    id: 'patient-002',
    abhaId: '9876543210123456',
    name: 'Priya Singh',
    age: 38,
    gender: 'female',
    phone: '+91-9123456789',
    village: 'Gwalior, Madhya Pradesh',
    occupation: 'homemaker',
    conditions: ['Anaemia', 'Vitamin D Deficiency']
  },
  {
    id: 'patient-003',
    abhaId: '5555666677778888',
    name: 'Vikram Patel',
    age: 52,
    gender: 'male',
    phone: '+91-8765432100',
    village: 'Ahmedabad, Gujarat',
    occupation: 'construction_worker',
    conditions: ['Chronic Back Pain', 'Hypertension']
  }
];

const mockCases = [
  {
    patientId: 'patient-001',
    patient: mockPatients[0],
    documents: [
      {
        id: 'doc-001',
        type: 'prescription',
        uploadedAt: new Date().toISOString(),
        status: 'complete',
        s3Url: 's3://bucket/doc-001.pdf',
        extractedEntities: {
          medications: [
            { name: 'Paracetamol', dosage: '500mg', frequency: '2x daily', confidence: 0.95 }
          ],
          diagnoses: [
            { name: 'Fever', confidence: 0.92 }
          ],
          procedures: [
            { name: 'Blood Test', confidence: 0.88 }
          ]
        }
      }
    ],
    eligibleBenefits: [
      {
        packageCode: 'PMJAY-001',
        packageName: 'Fever Management',
        procedureName: 'Blood test + Medication',
        packageRate: 50000,
        preAuthRequired: false,
        hospitalTier: 'primary',
        specialty: 'General Medicine'
      }
    ],
    lastUpdated: new Date().toISOString(),
    status: 'completed'
  },
  {
    patientId: 'patient-002',
    patient: mockPatients[1],
    documents: [],
    eligibleBenefits: [],
    lastUpdated: new Date().toISOString(),
    status: 'processing'
  },
  {
    patientId: 'patient-003',
    patient: mockPatients[2],
    documents: [],
    eligibleBenefits: [],
    lastUpdated: new Date().toISOString(),
    status: 'processing'
  }
];

// ============================================
// HEALTH CHECK
// ============================================

app.get('/health', (req, res) => {
  res.json({
    status: 'ok',
    server: 'SevaSetu Local API Server',
    mode: 'MOCK',
    timestamp: new Date().toISOString()
  });
});

// ============================================
// PATIENT ENDPOINTS
// ============================================

app.get('/patients', (req, res) => {
  res.json(mockPatients);
});

app.get('/patients/:patientId', (req, res) => {
  const patient = mockPatients.find(p => p.id === req.params.patientId);
  if (!patient) {
    return res.status(404).json({ error: 'Patient not found' });
  }
  res.json(patient);
});

app.post('/patients', (req, res) => {
  const newPatient = {
    id: `patient-${Date.now()}`,
    ...req.body,
    createdAt: new Date().toISOString()
  };
  mockPatients.push(newPatient);
  res.status(201).json(newPatient);
});

// ============================================
// CASE ENDPOINTS
// ============================================

app.get('/cases', (req, res) => {
  res.json(mockCases);
});

app.get('/cases/:caseId', (req, res) => {
  // Accept either a case id or a patientId (frontend uses patientId in routes)
  const key = req.params.caseId;
  let caseData = mockCases.find(c => c.id === key || c.patientId === key || c.patient?.id === key);
  if (!caseData) {
    return res.status(404).json({ error: 'Case not found' });
  }

  // Transform case shape to what the frontend expects
  const transformed = {
    patientId: caseData.patientId,
    patient: caseData.patient,
    // Map documents to frontend shape
    documents: (caseData.documents || []).map((d) => ({
      documentId: d.id || d.documentId || `doc-${Date.now()}`,
      type: d.type || d.fileType || 'unknown',
      uploadedAt: d.uploadedAt || d.uploadDate || new Date().toISOString(),
      s3Url: d.s3Url || d.url || '',
      // map extractedEntities -> extractedData
      extractedData: {
        medications: (d.extractedEntities?.medications || []).map((m) => m.name || m),
        conditions: (d.extractedEntities?.diagnoses || []).map((c) => c.name || c)
      }
    })),
    // Map eligibleBenefits -> benefits.matched
    benefits: {
      matched: (caseData.eligibleBenefits || []).map((b) => ({
        benefitId: b.packageCode || b.id || `benefit-${Date.now()}`,
        name: b.packageName || b.name || 'Benefit',
        description: b.procedureName || b.description || '',
        matchScore: b.matchScore ?? 0.85,
        provider: b.provider || 'Public',
        coverageAmount: b.packageRate || b.maxAmount || 0,
        eligibilityCriteria: b.eligibilityRequirements || [],
        voiceExplanation: null
      }))
    },
    status: caseData.status || 'processing',
    lastUpdated: caseData.lastUpdated || new Date().toISOString()
  };

  res.json(transformed);
});

// ============================================
// DOCUMENT UPLOAD ENDPOINT
// ============================================

app.post('/documents/upload', upload.single('file'), async (req, res) => {
  try {
    console.log('\n========== UPLOAD REQUEST ==========');
    console.log('📤 Upload request received');
    console.log('req.file object:', req.file);
    console.log('req.body:', req.body);
    console.log('=====================================\n');
    
    const file = req.file;
    const { patientId, documentType } = req.body;

    if (!file) {
      console.log('❌ No file received!');
      return res.status(400).json({
        error: 'No file uploaded',
        received: { file: !!file, patientId: !!patientId, documentType: !!documentType }
      });
    }

    if (!patientId || !documentType) {
      console.log('❌ Missing form fields - patientId:', !!patientId, 'documentType:', !!documentType);
      return res.status(400).json({
        error: 'Missing form fields',
        details: { file: !!file, patientId: !!patientId, documentType: !!documentType }
      });
    }

    const documentId = `doc-${Date.now()}`;
    const filePath = file.path;

    console.log(`✅ File received: ${file.originalname}`);
    console.log(`   Size: ${file.size} bytes`);
    console.log(`   Saved to: ${filePath}`);
    console.log(`👤 Patient ID: ${patientId}`);
    console.log(`📋 Document Type: ${documentType}`);

    // Simulate entity extraction
    const extractedEntities = {
      medications: [
        { name: 'Paracetamol', dosage: '500mg', frequency: '2x daily', confidence: 0.92 }
      ],
      diagnoses: [
        { name: 'Fever', confidence: 0.88 }
      ],
      procedures: [
        { name: 'Blood Test', confidence: 0.90 }
      ]
    };

    // Create case if doesn't exist - look up patient by ABHA ID
    let patient = mockPatients.find(p => p.abhaId === patientId || p.id === patientId);
    
    if (!patient) {
      console.log('❌ Patient not found - patientId:', patientId);
      console.log('Available patients:', mockPatients.map(p => ({ id: p.id, abhaId: p.abhaId, name: p.name })));
      return res.status(404).json({
        error: 'Patient not found',
        patientId,
        availableAbhaIds: mockPatients.map(p => p.abhaId)
      });
    }

    let caseData = mockCases.find(c => c.patientId === patient.id);
    if (!caseData) {
      caseData = {
        patientId: patient.id,
        patient,
        documents: [],
        eligibleBenefits: [],
        lastUpdated: new Date().toISOString(),
        status: 'processing'
      };
      mockCases.push(caseData);
    }

    // Add document to case
    const newDocument = {
      id: documentId,
      type: documentType,
      uploadedAt: new Date().toISOString(),
      status: 'complete',
      s3Url: `s3://bucket/${documentId}`,
      extractedEntities
    };

    caseData.documents.push(newDocument);
    caseData.status = 'processing';
    caseData.lastUpdated = new Date().toISOString();

    // Simulate benefit matching
    setTimeout(() => {
      if (!caseData.eligibleBenefits.length) {
        caseData.eligibleBenefits = [
          {
            packageCode: 'PMJAY-' + Date.now(),
            packageName: 'Document-based Treatment',
            procedureName: 'Consultation + Diagnostic',
            packageRate: 250000,
            preAuthRequired: false,
            hospitalTier: 'primary',
            specialty: 'General Medicine'
          }
        ];
        caseData.status = 'completed';
        caseData.lastUpdated = new Date().toISOString();
      }
    }, 1000);

    // Clean up temp file
    fs.unlinkSync(filePath);

    res.status(201).json({
      success: true,
      documentId,
      message: 'Document uploaded successfully',
      document: newDocument
    });
  } catch (error) {
    console.error('Upload error:', error);
    res.status(500).json({
      error: 'Failed to upload document',
      details: error.message
    });
  }
});

// ============================================
// DOCUMENT STATUS ENDPOINT
// ============================================

app.get('/documents/:documentId/status', (req, res) => {
  const { documentId } = req.params;

  // Find document in any case
  for (const caseData of mockCases) {
    const doc = caseData.documents.find(d => d.id === documentId);
    if (doc) {
      return res.json({
        documentId,
        status: doc.status,
        extractedText: doc.extractedText,
        entities: doc.entities,
        uploadDate: doc.uploadDate
      });
    }
  }

  res.status(404).json({ error: 'Document not found' });
});

// ============================================
// BENEFITS ENDPOINT
// ============================================

app.get('/benefits/:patientId', (req, res) => {
  const caseData = mockCases.find(c => c.patientId === req.params.patientId);

  if (!caseData) {
    return res.json({
      patientId: req.params.patientId,
      directMatches: [],
      relatedBenefits: [],
      totalCoverage: 0,
      eligibilityRequirements: []
    });
  }

  res.json({
    patientId: req.params.patientId,
    directMatches: caseData.eligibleBenefits || [],
    relatedBenefits: [],
    totalCoverage: (caseData.eligibleBenefits || []).reduce((sum, b) => sum + b.packageRate, 0),
    eligibilityRequirements: []
  });
});

// ============================================
// VOICE ENDPOINT
// ============================================

app.post('/voice/generate', (req, res) => {
  const { patientId, language } = req.body;

  if (!patientId || !language) {
    return res.status(400).json({
      error: 'Missing required fields: patientId, language'
    });
  }

  // Look up patient and case data to personalise the mock response
  const caseData = mockCases.find(c => c.patientId === patientId);
  const patient = caseData?.patient || mockPatients.find(p => p.id === patientId || p.abhaId === patientId);

  const patientName = patient?.name || patientId;
  const occupation = patient?.occupation || '';
  const conditions = (patient?.conditions || []).join(', ') || 'आपकी स्वास्थ्य समस्या';

  // Occupation-specific analogy for the closing line
  const occupationAnalogies = {
    'farmer': `जैसे आप अपनी फसल की देखभाल से अच्छी पैदावार लेते हैं, वैसे ही अपने शरीर की देखभाल से आप और भी ताकतवर बनेंगे।`,
    'construction_worker': `जैसे एक मज़बूत इमारत की नींव मज़बूत होती है, वैसे ही आपकी अच्छी सेहत आपके हर काम की नींव है।`,
    'homemaker': `जैसे आप घर को साफ और व्यवस्थित रखते हैं, वैसे ही शरीर की नियमित देखभाल से आप हमेशा स्वस्थ रहेंगे।`,
    'driver': `जैसे गाड़ी की नियमित सर्विसिंग से वो लंबे समय तक चलती है, वैसे ही दवाई और देखभाल से आप भी तंदुरुस्त रहेंगे।`,
    'shopkeeper': `जैसे दुकान में सही हिसाब-किताब रखने से काम अच्छा चलता है, वैसे ही दवाई समय पर लेने से सेहत का हिसाब सही रहता है।`,
    'teacher': `जैसे नियमित पढ़ाई से बच्चों का भविष्य बनता है, वैसे ही नियमित दवाई से आपका स्वास्थ्य सुधरेगा।`,
  };
  const closingAnalogy = occupationAnalogies[occupation] || 'आपने डॉक्टर के पास आकर बहुत समझदारी दिखाई है — यही आपकी असली ताकत है।';

  const mockText = `नमस्ते ${patientName} जी। आपने डॉक्टर के पास जाकर बहुत अच्छा कदम उठाया है — यह आपकी सूझबूझ और अपने परिवार के प्रति आपके प्यार को दर्शाता है। आपकी जांच में ${conditions} की बात सामने आई है। यह सुनकर घबराइए नहीं — यह समस्याएं पूरी तरह से नियंत्रण में रखी जा सकती हैं। डॉक्टर ने आपके लिए जो दवाइयाँ लिखी हैं, वे बहुत ज़रूरी हैं। इन्हें रोज़ सही समय पर लें, खाना खाने के बाद। दवाई कभी बीच में बंद मत करें — इससे आपका शरीर जल्दी और अच्छे से ठीक होगा। खाने में नमक और मीठे की मात्रा कम रखें, ताज़ी सब्जियाँ और दालें खाएं, और रोज़ थोड़ा टहलें। अगर सिर दर्द, चक्कर, या सांस लेने में तकलीफ हो तो फौरन डॉक्टर के पास जाएं। अगर आपके पास आयुष्मान भारत कार्ड है, तो सरकारी अस्पताल में इलाज बिल्कुल मुफ्त है — बस अपना आधार कार्ड साथ लेकर जाएं। ${closingAnalogy} अपना ख्याल रखें और अपनी आशा दीदी से संपर्क में रहें।`;

  res.json({
    success: true,
    audioUrl: null, // No real Polly available in local mock mode
    language,
    duration: 60,
    text: mockText,
    message: `Voice explanation generated in ${language} (mock mode — audio unavailable)`
  });
});

// ============================================
// SYNC ENDPOINT
// ============================================

app.post('/sync', (req, res) => {
  console.log('📤 Offline data synced');
  res.json({
    success: true,
    synced: Object.keys(req.body).length
  });
});

// ============================================
// SEARCH ENDPOINT
// ============================================

app.get('/patients/search', (req, res) => {
  const query = req.query.q?.toLowerCase() || '';

  const results = mockPatients.filter(
    p =>
      p.name.toLowerCase().includes(query) ||
      p.abhaId.includes(query)
  );

  res.json(results);
});

// ============================================
// ERROR HANDLERS
// ============================================

app.use((err, req, res, next) => {
  console.error('Error:', err);
  res.status(500).json({
    error: 'Internal server error',
    message: err.message
  });
});

app.use((req, res) => {
  res.status(404).json({
    error: 'Endpoint not found',
    path: req.path
  });
});

// ============================================
// START SERVER
// ============================================

app.listen(PORT, () => {
  console.log('\n========================================');
  console.log('  🚀 SevaSetu Local API Server');
  console.log('========================================');
  console.log(`✅ Server running on http://localhost:${PORT}`);
  console.log(`📋 Mode: MOCK (no AWS required)`);
  console.log(`\n📚 Available endpoints:`);
  console.log(`  GET  /health`);
  console.log(`  GET  /patients`);
  console.log(`  POST /patients`);
  console.log(`  GET  /cases`);
  console.log(`  POST /documents/upload`);
  console.log(`  GET  /documents/:id/status`);
  console.log(`  GET  /benefits/:patientId`);
  console.log(`  POST /voice/generate`);
  console.log(`  POST /sync`);
  console.log(`  GET  /patients/search?q=...`);
  console.log('\n🌐 Dashboard: http://localhost:3000');
  console.log('========================================\n');
});
