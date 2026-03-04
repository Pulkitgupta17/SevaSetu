import { useState, type CSSProperties } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, FileText, X, CheckCircle, AlertCircle, User } from 'lucide-react';
import { apiService } from '../services/api';

const DOC_TYPES = [
  { value: 'prescription', label: 'Prescription' },
  { value: 'lab_report', label: 'Lab Report' },
  { value: 'discharge_summary', label: 'Discharge Summary' },
  { value: 'medical_certificate', label: 'Medical Certificate' },
  { value: 'other', label: 'Other' },
];

const OCCUPATION_OPTIONS = [
  { value: '', label: 'Select occupation…' },
  { value: 'farmer', label: 'Farmer (किसान)' },
  { value: 'daily_wage_worker', label: 'Daily Wage Worker (दिहाड़ी मज़दूर)' },
  { value: 'construction_worker', label: 'Construction Worker (राजमिस्त्री / मज़दूर)' },
  { value: 'homemaker', label: 'Homemaker (गृहिणी)' },
  { value: 'shopkeeper', label: 'Shopkeeper (दुकानदार)' },
  { value: 'teacher', label: 'Teacher (शिक्षक)' },
  { value: 'driver', label: 'Driver (चालक)' },
  { value: 'student', label: 'Student (छात्र)' },
  { value: 'retired', label: 'Retired (सेवानिवृत्त)' },
  { value: 'other', label: 'Other' },
];

export function DocumentUpload() {
  const navigate = useNavigate();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [patientAbhaId, setPatientAbhaId] = useState('');
  const [patientName, setPatientName] = useState('');
  const [patientAge, setPatientAge] = useState('');
  const [patientGender, setPatientGender] = useState('');
  const [patientVillage, setPatientVillage] = useState('');
  const [patientOccupation, setPatientOccupation] = useState('');
  const [documentType, setDocumentType] = useState('prescription');
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<'idle' | 'success' | 'error'>('idle');
  const [errorMessage, setErrorMessage] = useState('');

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      const validTypes = ['image/jpeg', 'image/png', 'image/jpg', 'application/pdf'];
      if (!validTypes.includes(file.type)) {
        setErrorMessage('Please select a valid image (JPEG, PNG) or PDF file');
        setUploadStatus('error');
        return;
      }
      if (file.size > 10 * 1024 * 1024) {
        setErrorMessage('File size must be less than 10MB');
        setUploadStatus('error');
        return;
      }
      setSelectedFile(file);
      setUploadStatus('idle');
      setErrorMessage('');
    }
  };

  const handleUpload = async () => {
    if (!selectedFile || !patientAbhaId) {
      setErrorMessage('Please provide the patient ABHA ID and select a document file');
      setUploadStatus('error');
      return;
    }
    setIsUploading(true);
    setUploadStatus('idle');
    try {
      await apiService.uploadDocument(patientAbhaId, selectedFile, documentType, {
        name: patientName,
        age: patientAge,
        gender: patientGender,
        village: patientVillage,
        occupation: patientOccupation,
      });
      setUploadStatus('success');
      setSelectedFile(null);
      setPatientAbhaId('');
      setPatientName('');
      setPatientAge('');
      setPatientGender('');
      setPatientVillage('');
      setPatientOccupation('');
      setTimeout(() => navigate('/'), 2000);
    } catch (error) {
      setUploadStatus('error');
      setErrorMessage(error instanceof Error ? error.message : 'Upload failed');
    } finally {
      setIsUploading(false);
    }
  };

  const labelStyle: CSSProperties = { display: 'block', fontSize: '0.75rem', fontWeight: 600, marginBottom: '0.375rem', color: 'rgba(255,255,255,0.65)' };
  const sectionStyle: CSSProperties = { padding: '1rem', borderRadius: '0.75rem', background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.07)' };
  const sectionLabelStyle: CSSProperties = { fontSize: '0.7rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.08em', color: 'rgba(255,255,255,0.35)', marginBottom: '0.875rem' };

  return (
    <div style={{ width: '100%', maxWidth: '42rem', margin: '0 auto', padding: '2rem 1rem', position: 'relative', zIndex: 10 }}>
      {/* Back */}
      <button onClick={() => navigate('/')}
        style={{ display: 'inline-flex', alignItems: 'center', gap: '0.375rem', fontSize: '0.875rem', color: 'rgba(255,255,255,0.5)', background: 'none', border: 'none', cursor: 'pointer', marginBottom: '1.5rem', padding: 0 }}
        onMouseEnter={e => (e.currentTarget.style.color = '#fff')}
        onMouseLeave={e => (e.currentTarget.style.color = 'rgba(255,255,255,0.5)')}>
        ← Back to Dashboard
      </button>

      <div className="glass-strong" style={{ padding: '1.75rem', boxShadow: '0 20px 60px rgba(0,0,0,0.4)' }}>

        {/* Title */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.875rem', marginBottom: '1.75rem' }}>
          <div style={{ width: '2.5rem', height: '2.5rem', borderRadius: '0.625rem', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, background: 'linear-gradient(135deg, #FF9900 0%, #e8870a 100%)' }}>
            <Upload className="w-5 h-5" style={{ color: '#fff' }} />
          </div>
          <div>
            <h1 style={{ fontSize: '1.125rem', fontWeight: 700, color: '#fff' }}>Upload Medical Document</h1>
            <p style={{ fontSize: '0.75rem', marginTop: '0.125rem', color: 'rgba(255,255,255,0.45)' }}>
              Processed via AWS Textract + Comprehend Medical
            </p>
          </div>
        </div>

        {/* ── Patient Information ── */}
        <div style={{ ...sectionStyle, marginBottom: '1rem' }}>
          <p style={sectionLabelStyle}>Patient Information</p>

          {/* Row 1: Name + ABHA */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(11rem, 1fr))', gap: '0.875rem', marginBottom: '0.875rem' }}>
            <div>
              <label style={labelStyle}>Full Name</label>
              <div style={{ position: 'relative' }}>
                <User style={{ position: 'absolute', left: '0.75rem', top: '50%', transform: 'translateY(-50%)', width: '0.875rem', height: '0.875rem', color: 'rgba(255,255,255,0.3)', pointerEvents: 'none' }} />
                <input type="text" value={patientName} onChange={e => setPatientName(e.target.value)}
                  placeholder="e.g. Rajesh Kumar"
                  className="glass-input with-icon"
                  style={{ width: '100%' }}
                  disabled={isUploading} />
              </div>
            </div>
            <div>
              <label style={labelStyle}>ABHA ID <span style={{ color: '#fb923c' }}>*</span></label>
              <input type="text" value={patientAbhaId} onChange={e => setPatientAbhaId(e.target.value)}
                placeholder="e.g. ABHA-9876543210"
                className="glass-input"
                style={{ width: '100%' }}
                disabled={isUploading} />
            </div>
          </div>

          {/* Row 2: Age + Gender + Village */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(8rem, 1fr))', gap: '0.875rem', marginBottom: '0.875rem' }}>
            <div>
              <label style={labelStyle}>Age</label>
              <input type="number" value={patientAge} onChange={e => setPatientAge(e.target.value)}
                placeholder="e.g. 45" min="1" max="120"
                className="glass-input"
                style={{ width: '100%' }}
                disabled={isUploading} />
            </div>
            <div>
              <label style={labelStyle}>Gender</label>
              <select value={patientGender} onChange={e => setPatientGender(e.target.value)}
                className="glass-input"
                style={{ width: '100%' }}
                disabled={isUploading}>
                <option value="">Select…</option>
                <option value="male">Male</option>
                <option value="female">Female</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div>
              <label style={labelStyle}>Village / Town</label>
              <input type="text" value={patientVillage} onChange={e => setPatientVillage(e.target.value)}
                placeholder="e.g. Rampur"
                className="glass-input"
                style={{ width: '100%' }}
                disabled={isUploading} />
            </div>
          </div>

          {/* Occupation */}
          <div>
            <label style={labelStyle}>
              Occupation{' '}
              <span style={{ color: 'rgba(255,255,255,0.3)', fontWeight: 400 }}>(personalises audio explanation)</span>
            </label>
            <select value={patientOccupation} onChange={e => setPatientOccupation(e.target.value)}
              className="glass-input"
              style={{ width: '100%' }}
              disabled={isUploading}>
              {OCCUPATION_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </div>
        </div>

        {/* ── Document ── */}
        <div style={{ ...sectionStyle, marginBottom: '1rem' }}>
          <p style={sectionLabelStyle}>Document</p>

          <div style={{ marginBottom: '0.875rem' }}>
            <label style={labelStyle}>Document Type</label>
            <select value={documentType} onChange={e => setDocumentType(e.target.value)}
              className="glass-input"
              style={{ width: '100%' }}
              disabled={isUploading}>
              {DOC_TYPES.map(({ value, label }) => <option key={value} value={value}>{label}</option>)}
            </select>
          </div>

          <div>
            <label style={labelStyle}>Document File <span style={{ color: '#fb923c' }}>*</span></label>
            {!selectedFile ? (
              <label style={{
                display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
                width: '100%', minHeight: '9rem', borderRadius: '0.75rem', cursor: 'pointer',
                background: 'rgba(255,255,255,0.04)', border: '2px dashed rgba(255,255,255,0.15)',
                transition: 'background 0.2s, border-color 0.2s',
              }}
                onMouseEnter={e => { (e.currentTarget as HTMLElement).style.background = 'rgba(0,168,225,0.08)'; (e.currentTarget as HTMLElement).style.borderColor = 'rgba(0,168,225,0.4)'; }}
                onMouseLeave={e => { (e.currentTarget as HTMLElement).style.background = 'rgba(255,255,255,0.04)'; (e.currentTarget as HTMLElement).style.borderColor = 'rgba(255,255,255,0.15)'; }}>
                <Upload style={{ width: '2rem', height: '2rem', marginBottom: '0.5rem', color: 'rgba(255,255,255,0.25)' }} />
                <p style={{ fontSize: '0.875rem', color: '#fff', fontWeight: 500 }}>Click to upload or drag & drop</p>
                <p style={{ fontSize: '0.75rem', marginTop: '0.25rem', color: 'rgba(255,255,255,0.35)' }}>PNG, JPG, JPEG or PDF · Max 10MB</p>
                <input type="file" style={{ display: 'none' }} accept="image/jpeg,image/png,image/jpg,application/pdf" onChange={handleFileSelect} disabled={isUploading} />
              </label>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0.75rem', borderRadius: '0.75rem', background: 'rgba(74,222,128,0.08)', border: '1px solid rgba(74,222,128,0.2)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                  <div style={{ width: '2.25rem', height: '2.25rem', borderRadius: '0.5rem', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'rgba(74,222,128,0.15)' }}>
                    <FileText className="w-4 h-4" style={{ color: '#4ade80' }} />
                  </div>
                  <div>
                    <p style={{ fontSize: '0.875rem', fontWeight: 500, color: '#fff' }}>{selectedFile.name}</p>
                    <p style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.45)' }}>{(selectedFile.size / 1024 / 1024).toFixed(2)} MB</p>
                  </div>
                </div>
                {!isUploading && (
                  <button onClick={() => { setSelectedFile(null); setUploadStatus('idle'); }}
                    style={{ padding: '0.375rem', borderRadius: '0.5rem', background: 'none', border: 'none', cursor: 'pointer', color: 'rgba(255,255,255,0.4)' }}
                    onMouseEnter={e => (e.currentTarget.style.color = 'white')}
                    onMouseLeave={e => (e.currentTarget.style.color = 'rgba(255,255,255,0.4)')}>
                    <X className="w-4 h-4" />
                  </button>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Status messages */}
        {uploadStatus === 'success' && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', padding: '1rem', borderRadius: '0.75rem', marginBottom: '1rem', background: 'rgba(74,222,128,0.12)', border: '1px solid rgba(74,222,128,0.25)' }}>
            <CheckCircle style={{ width: '1.25rem', height: '1.25rem', flexShrink: 0, color: '#4ade80' }} />
            <div>
              <p style={{ fontSize: '0.875rem', fontWeight: 600, color: '#4ade80' }}>Upload successful!</p>
              <p style={{ fontSize: '0.75rem', marginTop: '0.125rem', color: 'rgba(255,255,255,0.5)' }}>AWS pipeline running — redirecting to dashboard…</p>
            </div>
          </div>
        )}
        {uploadStatus === 'error' && errorMessage && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', padding: '1rem', borderRadius: '0.75rem', marginBottom: '1rem', background: 'rgba(239,68,68,0.12)', border: '1px solid rgba(239,68,68,0.25)' }}>
            <AlertCircle style={{ width: '1.25rem', height: '1.25rem', flexShrink: 0, color: '#f87171' }} />
            <p style={{ fontSize: '0.875rem', color: '#fca5a5' }}>{errorMessage}</p>
          </div>
        )}

        {/* Actions */}
        <div style={{ display: 'flex', gap: '0.75rem', marginBottom: '0.75rem' }}>
          <button onClick={handleUpload} disabled={!selectedFile || !patientAbhaId || isUploading}
            className="btn-primary"
            style={{ flex: 1, padding: '0.75rem 1.25rem' }}>
            {isUploading ? (
              <><div style={{ width: '1rem', height: '1rem', borderRadius: '50%', border: '2px solid rgba(0,0,0,0.3)', borderTopColor: 'rgba(0,0,0,0.8)', animation: 'spin 0.8s linear infinite' }} />Processing via AWS…</>
            ) : (
              <><Upload className="w-4 h-4" />Upload & Process</>
            )}
          </button>
          <button onClick={() => navigate('/')} disabled={isUploading}
            className="btn-secondary"
            style={{ padding: '0.75rem 1.5rem' }}>
            Cancel
          </button>
        </div>

        <p style={{ fontSize: '0.7rem', textAlign: 'center', color: 'rgba(255,255,255,0.25)' }}>
          Document → S3 → Textract → Comprehend Medical → PM-JAY matching
        </p>
      </div>
    </div>
  );
}

