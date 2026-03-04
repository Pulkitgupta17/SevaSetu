import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Search, Upload, Wifi, WifiOff, Users, Clock, CheckCircle, AlertTriangle } from 'lucide-react';
import { apiService } from '../services/api';
import { usePatientStore } from '../stores/usePatientStore';
import { PatientCaseCard } from '../components/PatientCaseCard';
import type { PatientCase } from '../types';

type FilterStatus = 'all' | 'processing' | 'completed' | 'attention';

const FILTER_OPTIONS: { value: FilterStatus; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'processing', label: 'Processing' },
  { value: 'completed', label: 'Completed' },
  { value: 'attention', label: 'Needs Attention' },
];

export function Dashboard() {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');
  const [filterStatus, setFilterStatus] = useState<FilterStatus>('all');

  const { cases, setCases, syncStatus } = usePatientStore();

  const { data: fetchedCases, isLoading: isFetching } = useQuery({
    queryKey: ['patient-cases'],
    queryFn: () => apiService.getPatientCases(),
    refetchInterval: 30000,
    enabled: syncStatus.isOnline
  });

  useEffect(() => {
    if (fetchedCases) setCases(fetchedCases);
  }, [fetchedCases, setCases]);

  const filteredCases = cases.filter((c: PatientCase) => {
    if (!c.patient) return false;
    const matchesSearch =
      c.patient.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.patient.abhaId?.includes(searchQuery);
    const matchesFilter =
      filterStatus === 'all' ||
      (filterStatus === 'processing' && c.status === 'processing') ||
      (filterStatus === 'completed' && c.status === 'completed') ||
      (filterStatus === 'attention' && c.status === 'requires_attention');
    return matchesSearch && matchesFilter;
  });

  const stats = {
    total: cases.length,
    processing: cases.filter((c: PatientCase) => c.status === 'processing').length,
    completed: cases.filter((c: PatientCase) => c.status === 'completed').length,
    attention: cases.filter((c: PatientCase) => c.status === 'requires_attention').length,
  };

  const statCards = [
    { label: 'Total Patients', value: stats.total, icon: Users, color: '#00a8e1', bg: 'rgba(0,168,225,0.12)', border: 'rgba(0,168,225,0.2)' },
    { label: 'Processing', value: stats.processing, icon: Clock, color: '#60a5fa', bg: 'rgba(96,165,250,0.12)', border: 'rgba(96,165,250,0.2)' },
    { label: 'Completed', value: stats.completed, icon: CheckCircle, color: '#4ade80', bg: 'rgba(74,222,128,0.12)', border: 'rgba(74,222,128,0.2)' },
    { label: 'Needs Attention', value: stats.attention, icon: AlertTriangle, color: '#fb923c', bg: 'rgba(251,146,60,0.12)', border: 'rgba(251,146,60,0.2)' },
  ];

  return (
    <div style={{ width: '100%', maxWidth: '72rem', margin: '0 auto', padding: '2rem 1rem', position: 'relative', zIndex: 10 }}>

      {/* Page Header */}
      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'flex-end', justifyContent: 'space-between', gap: '1rem', marginBottom: '2rem' }}>
        <div>
          <p style={{ fontSize: '0.7rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', color: 'rgba(255,255,255,0.3)', marginBottom: '0.25rem' }}>
            Overview
          </p>
          <h1 style={{ fontSize: 'clamp(1.5rem, 4vw, 1.875rem)', fontWeight: 800, color: '#fff' }}>Patient Cases</h1>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
          <div style={{
            display: 'inline-flex', alignItems: 'center', gap: '0.375rem',
            fontSize: '0.75rem', padding: '0.375rem 0.75rem', borderRadius: '9999px',
            background: syncStatus.isOnline ? 'rgba(74,222,128,0.10)' : 'rgba(251,146,60,0.10)',
            border: `1px solid ${syncStatus.isOnline ? 'rgba(74,222,128,0.2)' : 'rgba(251,146,60,0.2)'}`,
            color: syncStatus.isOnline ? '#4ade80' : '#fb923c',
          }}>
            {syncStatus.isOnline ? <><Wifi className="w-3 h-3" /> Live</> : <><WifiOff className="w-3 h-3" /> Offline</>}
          </div>
          <button onClick={() => navigate('/upload')} className="btn-primary">
            <Upload className="w-4 h-4" />
            Upload Document
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="stat-grid">
        {statCards.map(({ label, value, icon: Icon, color, bg, border }) => (
          <div key={label} className="glass" style={{ padding: '1.125rem 1.25rem', boxShadow: '0 4px 24px rgba(0,0,0,0.2)' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.625rem' }}>
              <div style={{ width: '2.25rem', height: '2.25rem', borderRadius: '0.625rem', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, background: bg, border: `1px solid ${border}` }}>
                <Icon className="w-4 h-4" style={{ color }} />
              </div>
              <p style={{ fontSize: '1.5rem', fontWeight: 800, color: '#fff' }}>{value}</p>
            </div>
            <p style={{ fontSize: '0.75rem', fontWeight: 500, color: 'rgba(255,255,255,0.4)' }}>{label}</p>
          </div>
        ))}
      </div>

      {/* Search + Filter */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1.5rem', alignItems: 'center' }}>
        <div style={{ position: 'relative', flex: '1 1 16rem', minWidth: '13rem' }}>
          <Search style={{
            position: 'absolute', left: '0.75rem', top: '50%', transform: 'translateY(-50%)',
            width: '1rem', height: '1rem', color: 'rgba(255,255,255,0.3)', pointerEvents: 'none',
          }} />
          <input
            type="text"
            placeholder="Search by name or ABHA ID…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="glass-input with-icon"
            style={{ width: '100%' }}
          />
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', alignItems: 'center', flexShrink: 0 }}>
          {FILTER_OPTIONS.map(({ value, label }) => (
            <button
              key={value}
              onClick={() => setFilterStatus(value)}
              style={{
                padding: '0.5rem 0.875rem', borderRadius: '0.5rem',
                fontSize: '0.75rem', fontWeight: 600,
                cursor: 'pointer', whiteSpace: 'nowrap',
                background: filterStatus === value ? 'rgba(0,168,225,0.18)' : 'rgba(255,255,255,0.05)',
                color: filterStatus === value ? '#00a8e1' : 'rgba(255,255,255,0.45)',
                border: filterStatus === value ? '1px solid rgba(0,168,225,0.3)' : '1px solid rgba(255,255,255,0.08)',
              }}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Cases list */}
      {isFetching && cases.length === 0 ? (
        <div className="glass" style={{ padding: '4rem 2rem', textAlign: 'center' }}>
          <div style={{ width: '2.5rem', height: '2.5rem', borderRadius: '50%', margin: '0 auto 1rem', border: '2px solid rgba(0,168,225,0.2)', borderTopColor: '#00a8e1', animation: 'spin 0.8s linear infinite' }} />
          <p style={{ color: 'rgba(255,255,255,0.4)' }}>Loading cases…</p>
        </div>
      ) : filteredCases.length === 0 ? (
        <div className="glass" style={{ padding: '3rem 2rem', textAlign: 'center' }}>
          <Users style={{ width: '3rem', height: '3rem', margin: '0 auto 1rem', color: 'rgba(255,255,255,0.15)' }} />
          <p style={{ color: '#fff', fontWeight: 600, marginBottom: '0.5rem' }}>No cases found</p>
          <p style={{ fontSize: '0.875rem', color: 'rgba(255,255,255,0.35)', marginBottom: '1.25rem' }}>
            {cases.length === 0 ? 'Upload a medical document to get started.' : 'Try adjusting your search or filter.'}
          </p>
          {cases.length === 0 && (
            <button onClick={() => navigate('/upload')} className="btn-primary">Upload First Document</button>
          )}
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          {filteredCases.map((patientCase: PatientCase) => (
            <PatientCaseCard
              key={patientCase.patientId}
              patientCase={patientCase}
              onClick={() => navigate(`/patients/${patientCase.patientId}`)}
            />
          ))}
        </div>
      )}

      {!syncStatus.isOnline && (syncStatus.pendingUploads > 0 || syncStatus.pendingUpdates > 0) && (
        <div className="glass-strong" style={{ position: 'fixed', bottom: '1.5rem', right: '1rem', padding: '1rem 1.25rem', zIndex: 100, borderColor: 'rgba(251,146,60,0.3)' }}>
          <p style={{ fontSize: '0.875rem', fontWeight: 600, color: '#fb923c' }}>⚠ Pending sync: {syncStatus.pendingUploads} uploads</p>
          <p style={{ fontSize: '0.75rem', marginTop: '0.25rem', color: 'rgba(255,255,255,0.4)' }}>Will sync when online</p>
        </div>
      )}
    </div>
  );
}
