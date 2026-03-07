import { useState, useRef, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, FileText, Shield, Download, Volume2, Loader2, ChevronRight, Briefcase } from 'lucide-react';
import { format } from 'date-fns';
import { apiService } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

export function PatientDetail() {
  const { patientId } = useParams<{ patientId: string }>();
  const navigate = useNavigate();
  const [playingAudio, setPlayingAudio] = useState<HTMLAudioElement | null>(null);
  const [generatingVoice, setGeneratingVoice] = useState(false);
  const [voiceUrl, setVoiceUrl] = useState<string | null>(null);
  const [voiceText, setVoiceText] = useState<string | null>(null);
  const [showTranscript, setShowTranscript] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);

  const { data: patientCase, isLoading } = useQuery({
    queryKey: ['patient-case', patientId],
    queryFn: () => apiService.getPatientCase(patientId!),
    enabled: !!patientId
  });

  // Auto-play via the visible <audio> element whenever a new voice URL is set
  useEffect(() => {
    if (voiceUrl && audioRef.current) {
      audioRef.current.play().catch(() => {
        // Auto-play blocked by browser — user can press play manually
      });
    }
  }, [voiceUrl]);

  const handleGenerateVoice = async () => {
    if (!patientId) return;
    setGeneratingVoice(true);
    // Stop any audio that is currently playing
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
    if (playingAudio) {
      playingAudio.pause();
      setPlayingAudio(null);
    }
    try {
      const result = await apiService.generateVoiceExplanation(patientId, 'hi');
      if (result.audioUrl || result.text) {
        setVoiceUrl(result.audioUrl || null);
        setVoiceText(result.text || null);
        // Auto-play is handled by the useEffect above when voiceUrl changes
      }
    } catch (e) {
      console.error('Voice generation failed:', e);
    } finally {
      setGeneratingVoice(false);
    }
  };

  const handlePlayBenefitAudio = (url: string) => {
    // Stop the main voice player first
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
    if (playingAudio) {
      playingAudio.pause();
      setPlayingAudio(null);
    }
    const audio = new Audio(url);
    setPlayingAudio(audio);
    audio.play();
    audio.onended = () => setPlayingAudio(null);
  };

  if (isLoading) {
    return (
      <div style={{ maxWidth: '64rem', margin: '0 auto', padding: '3rem 1rem', textAlign: 'center', position: 'relative', zIndex: 10 }}>
        <div style={{ width: '3rem', height: '3rem', borderRadius: '50%', margin: '0 auto 1rem', border: '3px solid rgba(0,168,225,0.2)', borderTopColor: '#00a8e1', animation: 'spin 0.8s linear infinite' }} />
        <p style={{ color: 'rgba(255,255,255,0.5)' }}>Loading patient details…</p>
      </div>
    );
  }

  if (!patientCase) {
    return (
      <div style={{ maxWidth: '64rem', margin: '0 auto', padding: '3rem 1rem', textAlign: 'center', position: 'relative', zIndex: 10 }}>
        <p style={{ color: '#fff' }}>Patient case not found</p>
        <button onClick={() => navigate('/')} className="btn-blue" style={{ marginTop: '1rem', padding: '0.625rem 1.25rem', fontSize: '0.875rem' }}>Back to Dashboard</button>
      </div>
    );
  }

  const { patient, documents, benefits, status, lastUpdated } = patientCase;
  const benefitList = benefits?.matched || [];
  const occupation = (patient as any)?.occupation || '';

  return (
    <div style={{ maxWidth: '64rem', margin: '0 auto', padding: '2rem 1rem', position: 'relative', zIndex: 10 }}>
      {/* Back */}
      <button onClick={() => navigate('/')}
        style={{ display: 'inline-flex', alignItems: 'center', gap: '0.375rem', fontSize: '0.875rem', background: 'none', border: 'none', cursor: 'pointer', marginBottom: '1.5rem', padding: 0, color: 'rgba(255,255,255,0.5)' }}
        onMouseEnter={e => (e.currentTarget.style.color = '#fff')}
        onMouseLeave={e => (e.currentTarget.style.color = 'rgba(255,255,255,0.5)')}>
        <ArrowLeft style={{ width: '1rem', height: '1rem' }} /> Back to Dashboard
      </button>

      {/* Patient Header */}
      <div className="glass-strong" style={{ padding: '1.5rem', marginBottom: '1.5rem', boxShadow: '0 8px 32px rgba(0,0,0,0.3)' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'flex-start', gap: '1rem 1.5rem' }}>
          {/* Left: avatar + identity */}
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: '1rem', flex: 1, minWidth: '16rem' }}>
            <div style={{ width: '3.5rem', height: '3.5rem', borderRadius: '0.875rem', flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.25rem', fontWeight: 700, color: '#fff', background: 'linear-gradient(135deg, #00a8e1 0%, #0078b4 100%)', boxShadow: '0 4px 16px rgba(0,168,225,0.3)' }}>
              {patient?.name?.charAt(0)?.toUpperCase() || '?'}
            </div>
            <div style={{ minWidth: 0, flex: 1 }}>
              <h1 style={{ fontSize: '1.25rem', fontWeight: 700, color: '#fff', lineHeight: 1.3 }}>{patient?.name || 'Unknown Patient'}</h1>
              <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '0 0.5rem', marginTop: '0.25rem', fontSize: '0.875rem', color: 'rgba(255,255,255,0.5)' }}>
                <span>ABHA: <span style={{ color: '#fff' }}>{patient?.abhaId || 'N/A'}</span></span>
                {patient?.age ? <><span>·</span><span>{patient.age} yrs</span></> : null}
                {patient?.gender ? <><span>·</span><span style={{ textTransform: 'capitalize' }}>{patient.gender}</span></> : null}
                {(patient?.village || patient?.location) ? <><span>·</span><span>{patient.village || patient.location}</span></> : null}
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '0.5rem', marginTop: '0.5rem' }}>
                <StatusBadge status={status} />
                {occupation && (
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.25rem', padding: '0.125rem 0.625rem', borderRadius: '9999px', fontSize: '0.75rem', fontWeight: 500, background: 'rgba(255,153,0,0.12)', color: '#fdba74', border: '1px solid rgba(255,153,0,0.2)' }}>
                    <Briefcase style={{ width: '0.75rem', height: '0.75rem' }} />
                    {occupation.replace(/_/g, ' ')}
                  </span>
                )}
              </div>
            </div>
          </div>

          {/* Right: voice button */}
          <div style={{ flexShrink: 0 }}>
            <button onClick={handleGenerateVoice} disabled={generatingVoice}
              style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', padding: '0.75rem 1.25rem', borderRadius: '0.75rem', fontSize: '0.875rem', fontWeight: 600, cursor: generatingVoice ? 'default' : 'pointer', transition: 'all 0.2s', background: generatingVoice ? 'rgba(255,255,255,0.06)' : 'linear-gradient(135deg, rgba(255,153,0,0.25) 0%, rgba(255,153,0,0.1) 100%)', border: '1px solid rgba(255,153,0,0.35)', color: generatingVoice ? 'rgba(255,255,255,0.4)' : '#FF9900' }}>
              {generatingVoice
                ? <><Loader2 style={{ width: '1rem', height: '1rem', animation: 'spin 1s linear infinite' }} /> Generating…</>
                : <><Volume2 style={{ width: '1rem', height: '1rem' }} /> Listen in Hindi</>}
            </button>
          </div>
        </div>

        {/* Voice player — shown when audio URL or transcript text is available */}
        {(voiceUrl || voiceText) && (
          <div style={{ marginTop: '1rem', borderRadius: '0.75rem', overflow: 'hidden', background: 'rgba(255,153,0,0.07)', border: '1px solid rgba(255,153,0,0.2)' }}>
            {voiceUrl && (
              <div style={{ padding: '0.75rem 1rem', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                <Volume2 style={{ width: '1rem', height: '1rem', flexShrink: 0, color: '#FF9900' }} />
                <audio
                  ref={audioRef}
                  controls
                  src={voiceUrl}
                  style={{ flex: 1, height: '2rem', minWidth: 0, filter: 'invert(1) hue-rotate(180deg)' }}
                  onEnded={() => {}}
                />
                {voiceText && (
                  <button onClick={() => setShowTranscript(v => !v)}
                    style={{ flexShrink: 0, fontSize: '0.75rem', padding: '0.375rem 0.75rem', borderRadius: '0.5rem', border: '1px solid rgba(255,255,255,0.1)', cursor: 'pointer', background: showTranscript ? 'rgba(255,153,0,0.2)' : 'rgba(255,255,255,0.06)', color: showTranscript ? '#FF9900' : 'rgba(255,255,255,0.5)' }}>
                    {showTranscript ? 'Hide' : 'Read Text'}
                  </button>
                )}
              </div>
            )}
            {/* Show transcript toggle button even when there is no audio URL */}
            {!voiceUrl && voiceText && (
              <div style={{ padding: '0.75rem 1rem', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                <Volume2 style={{ width: '1rem', height: '1rem', flexShrink: 0, color: '#FF9900' }} />
                <span style={{ flex: 1, fontSize: '0.8rem', color: 'rgba(255,255,255,0.5)' }}>Audio unavailable in this environment</span>
                <button onClick={() => setShowTranscript(v => !v)}
                  style={{ flexShrink: 0, fontSize: '0.75rem', padding: '0.375rem 0.75rem', borderRadius: '0.5rem', border: '1px solid rgba(255,255,255,0.1)', cursor: 'pointer', background: showTranscript ? 'rgba(255,153,0,0.2)' : 'rgba(255,255,255,0.06)', color: showTranscript ? '#FF9900' : 'rgba(255,255,255,0.5)' }}>
                  {showTranscript ? 'Hide' : 'Read Text'}
                </button>
              </div>
            )}
            {showTranscript && voiceText && (
              <div style={{ padding: '0.5rem 1rem 1rem', borderTop: '1px solid rgba(255,153,0,0.15)' }}>
                <p style={{ fontSize: '0.7rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.08em', color: 'rgba(255,153,0,0.6)', marginBottom: '0.5rem' }}>Hindi Transcript</p>
                <p style={{ fontSize: '0.875rem', lineHeight: '1.8', color: 'rgba(255,255,255,0.75)', fontFamily: '"Noto Sans Devanagari", sans-serif' }}>{voiceText}</p>
              </div>
            )}
          </div>
        )}

        {/* Conditions */}
        {patient?.conditions && patient.conditions.length > 0 && (
          <div style={{ marginTop: '1rem', paddingTop: '1rem', display: 'flex', flexWrap: 'wrap', gap: '0.5rem', borderTop: '1px solid rgba(255,255,255,0.08)' }}>
            {patient.conditions.map((c: string, i: number) => (
              <span key={i} style={{ padding: '0.25rem 0.75rem', borderRadius: '9999px', fontSize: '0.75rem', fontWeight: 500, background: 'rgba(239,68,68,0.15)', color: '#fca5a5', border: '1px solid rgba(239,68,68,0.2)' }}>{c}</span>
            ))}
          </div>
        )}

        <p style={{ fontSize: '0.75rem', marginTop: '1rem', color: 'rgba(255,255,255,0.3)' }}>
          Last updated: {format(new Date(lastUpdated || new Date()), 'PPpp')}
        </p>
      </div>

      {/* Two-column grid */}
      <div className="detail-grid">
        {/* Documents */}
        <div className="glass" style={{ padding: '1.5rem', boxShadow: '0 4px 24px rgba(0,0,0,0.25)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1.25rem' }}>
            <div style={{ width: '2rem', height: '2rem', borderRadius: '0.5rem', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'rgba(96,165,250,0.15)' }}>
              <FileText style={{ width: '1rem', height: '1rem', color: '#60a5fa' }} />
            </div>
            <h2 style={{ fontSize: '0.9375rem', fontWeight: 600, color: '#fff', flex: 1 }}>Medical Documents</h2>
            <span style={{ fontSize: '0.75rem', padding: '0.125rem 0.5rem', borderRadius: '9999px', background: 'rgba(96,165,250,0.15)', color: '#60a5fa' }}>{documents?.length || 0}</span>
          </div>

          {!documents?.length ? (
            <p style={{ fontSize: '0.875rem', textAlign: 'center', padding: '2rem 0', color: 'rgba(255,255,255,0.3)' }}>No documents uploaded yet</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              {documents.map((doc: any) => (
                <div key={doc.documentId} style={{ padding: '1rem', borderRadius: '0.75rem', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)' }}>
                  <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                    <div>
                      <h4 style={{ fontSize: '0.875rem', fontWeight: 600, color: '#fff', textTransform: 'capitalize' }}>{doc.type?.replace('_', ' ')}</h4>
                      <p style={{ fontSize: '0.75rem', marginTop: '0.125rem', color: 'rgba(255,255,255,0.4)' }}>{format(new Date(doc.uploadedAt), 'PPp')}</p>
                    </div>
                    {doc.s3Url && (
                      <button onClick={() => window.open(doc.s3Url, '_blank')}
                        style={{ padding: '0.375rem', background: 'none', border: 'none', cursor: 'pointer', color: 'rgba(0,168,225,0.7)' }}
                        onMouseEnter={e => (e.currentTarget.style.color = '#00a8e1')}
                        onMouseLeave={e => (e.currentTarget.style.color = 'rgba(0,168,225,0.7)')}>
                        <Download style={{ width: '1rem', height: '1rem' }} />
                      </button>
                    )}
                  </div>
                  {doc.extractedData && (
                    <div style={{ marginTop: '0.5rem', paddingTop: '0.5rem', display: 'flex', flexWrap: 'wrap', gap: '0.375rem', borderTop: '1px solid rgba(255,255,255,0.06)' }}>
                      {doc.extractedData.conditions?.map((c: string, i: number) => (
                        <span key={i} style={{ padding: '0.125rem 0.5rem', borderRadius: '0.25rem', fontSize: '0.75rem', background: 'rgba(239,68,68,0.12)', color: '#fca5a5' }}>{c}</span>
                      ))}
                      {doc.extractedData.medications?.map((m: string, i: number) => (
                        <span key={i} style={{ padding: '0.125rem 0.5rem', borderRadius: '0.25rem', fontSize: '0.75rem', background: 'rgba(96,165,250,0.12)', color: '#93c5fd' }}>{m}</span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Benefits */}
        <div className="glass" style={{ padding: '1.5rem', boxShadow: '0 4px 24px rgba(0,0,0,0.25)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1.25rem' }}>
            <div style={{ width: '2rem', height: '2rem', borderRadius: '0.5rem', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'rgba(74,222,128,0.15)' }}>
              <Shield style={{ width: '1rem', height: '1rem', color: '#4ade80' }} />
            </div>
            <h2 style={{ fontSize: '0.9375rem', fontWeight: 600, color: '#fff', flex: 1 }}>PM-JAY Matched Benefits</h2>
            <span style={{ fontSize: '0.75rem', padding: '0.125rem 0.5rem', borderRadius: '9999px', background: 'rgba(74,222,128,0.15)', color: '#4ade80' }}>{benefitList.length}</span>
          </div>

          {benefitList.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '2rem 0' }}>
              <Shield style={{ width: '2.5rem', height: '2.5rem', margin: '0 auto 0.75rem', color: 'rgba(255,255,255,0.15)' }} />
              <p style={{ fontSize: '0.875rem', color: 'rgba(255,255,255,0.3)' }}>No benefits matched yet</p>
              <p style={{ fontSize: '0.75rem', marginTop: '0.25rem', color: 'rgba(255,255,255,0.2)' }}>Upload a medical document to trigger matching</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              {benefitList.map((benefit: any) => (
                <div key={benefit.benefitId || benefit.packageCode} style={{ padding: '1rem', borderRadius: '0.75rem', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)' }}>
                  <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                    <div style={{ flex: 1, paddingRight: '0.75rem' }}>
                      <h4 style={{ fontSize: '0.875rem', fontWeight: 600, color: '#fff', lineHeight: 1.3 }}>{benefit.name || benefit.packageName}</h4>
                      {benefit.description && <p style={{ fontSize: '0.75rem', marginTop: '0.25rem', color: 'rgba(255,255,255,0.45)' }}>{benefit.description}</p>}
                    </div>
                    {benefit.matchScore != null && (
                      <span style={{ flexShrink: 0, fontSize: '0.75rem', fontWeight: 700, padding: '0.25rem 0.5rem', borderRadius: '9999px', background: 'rgba(74,222,128,0.15)', color: '#4ade80' }}>
                        {Math.round(benefit.matchScore * 100)}%
                      </span>
                    )}
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem', fontSize: '0.75rem', marginBottom: '0.5rem', color: 'rgba(255,255,255,0.45)' }}>
                    {benefit.provider && <div><span style={{ color: 'rgba(255,255,255,0.3)' }}>Provider: </span><span style={{ color: '#fff' }}>{benefit.provider}</span></div>}
                    {benefit.coverageAmount && <div><span style={{ color: 'rgba(255,255,255,0.3)' }}>Coverage: </span><span style={{ color: '#4ade80', fontWeight: 700 }}>{benefit.coverageAmount}</span></div>}
                  </div>
                  {benefit.voiceExplanation && (
                    <button onClick={() => handlePlayBenefitAudio(benefit.voiceExplanation)}
                      style={{ display: 'inline-flex', alignItems: 'center', gap: '0.375rem', fontSize: '0.75rem', padding: '0.375rem 0.75rem', borderRadius: '0.5rem', marginTop: '0.25rem', background: 'rgba(255,153,0,0.1)', color: '#FF9900', border: '1px solid rgba(255,153,0,0.2)', cursor: 'pointer' }}>
                      <Volume2 style={{ width: '0.875rem', height: '0.875rem' }} /> Play Hindi Explanation
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* PM-JAY info */}
      <div className="glass" style={{ marginTop: '1.25rem', padding: '1rem', display: 'flex', alignItems: 'flex-start', gap: '0.75rem', borderColor: 'rgba(0,168,225,0.2)' }}>
        <ChevronRight style={{ width: '1rem', height: '1rem', flexShrink: 0, marginTop: '0.125rem', color: '#00a8e1' }} />
        <p style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.5)' }}>
          Benefits matched using real PM-JAY HBP packages via AWS DynamoDB.
          To enroll, contact nearest PM-JAY empanelled hospital with ABHA ID and Aadhaar card.
        </p>
      </div>
    </div>
  );
}
