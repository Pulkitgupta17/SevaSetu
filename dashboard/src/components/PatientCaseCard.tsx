import { format } from 'date-fns';
import { User, Calendar, FileText, Shield, Briefcase } from 'lucide-react';
import { StatusBadge } from './StatusBadge';
import type { PatientCase } from '../types';

interface PatientCaseCardProps {
  patientCase: PatientCase;
  onClick: () => void;
}

export function PatientCaseCard({ patientCase, onClick }: PatientCaseCardProps) {
  const { patient, documents, benefits, status, lastUpdated } = patientCase;
  const benefitCount = benefits?.matched?.length || 0;
  const location = patient?.village || patient?.location || '';

  return (
    <div
      onClick={onClick}
      className="glass glass-hover"
      style={{ padding: '0.875rem 1.125rem', cursor: 'pointer', boxShadow: '0 2px 16px rgba(0,0,0,0.2)' }}
    >
      {/* Main row */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
        {/* Avatar */}
        <div style={{
          width: '2.5rem', height: '2.5rem', borderRadius: '50%', flexShrink: 0,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: '0.875rem', fontWeight: 700, color: '#fff',
          background: 'linear-gradient(135deg, #00a8e1 0%, #0078b4 100%)',
        }}>
          {patient?.name ? patient.name.charAt(0).toUpperCase() : <User className="w-4 h-4" />}
        </div>

        {/* Patient info */}
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
            <span style={{ fontSize: '0.875rem', fontWeight: 600, color: '#fff' }}>
              {patient?.name || 'Unknown Patient'}
            </span>
            <StatusBadge status={status} />
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '0 0.5rem', marginTop: '0.125rem' }}>
            <span style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.4)' }}>{patient?.abhaId || 'N/A'}</span>
            {patient?.age ? <span style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.35)' }}>· {patient.age} yrs</span> : null}
            {patient?.gender ? <span style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.35)', textTransform: 'capitalize' }}>· {patient.gender}</span> : null}
            {location ? <span style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.35)' }}>· {location}</span> : null}
          </div>
        </div>

        {/* Stats */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.875rem', flexShrink: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }} title="Documents">
            <FileText style={{ width: '0.875rem', height: '0.875rem', color: '#60a5fa' }} />
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#fff' }}>{documents?.length || 0}</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }} title="PM-JAY Benefits">
            <Shield style={{ width: '0.875rem', height: '0.875rem', color: benefitCount > 0 ? '#4ade80' : 'rgba(255,255,255,0.25)' }} />
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: benefitCount > 0 ? '#4ade80' : 'rgba(255,255,255,0.35)' }}>{benefitCount}</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', color: 'rgba(255,255,255,0.35)' }}>
            <Calendar style={{ width: '0.875rem', height: '0.875rem' }} />
            <span style={{ fontSize: '0.75rem' }}>{format(new Date(lastUpdated || new Date()), 'MMM d')}</span>
          </div>
        </div>
      </div>

      {/* Bottom chips: occupation + conditions */}
      {((patient?.conditions && patient.conditions.length > 0) || patient?.occupation) && (
        <div style={{ marginTop: '0.625rem', paddingTop: '0.625rem', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '0.375rem', borderTop: '1px solid rgba(255,255,255,0.06)' }}>
          {patient?.occupation && (
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.25rem', padding: '0.125rem 0.5rem', borderRadius: '9999px', fontSize: '0.7rem', background: 'rgba(255,153,0,0.10)', color: '#fdba74', border: '1px solid rgba(255,153,0,0.18)' }}>
              <Briefcase style={{ width: '0.7rem', height: '0.7rem' }} />
              {patient.occupation.replace(/_/g, ' ')}
            </span>
          )}
          {patient?.conditions?.slice(0, 3).map((condition: string, idx: number) => (
            <span key={idx} style={{ padding: '0.125rem 0.5rem', borderRadius: '9999px', fontSize: '0.7rem', background: 'rgba(239,68,68,0.12)', color: '#fca5a5', border: '1px solid rgba(239,68,68,0.15)' }}>
              {condition}
            </span>
          ))}
          {patient?.conditions && patient.conditions.length > 3 && (
            <span style={{ padding: '0.125rem 0.5rem', borderRadius: '9999px', fontSize: '0.7rem', background: 'rgba(255,255,255,0.06)', color: 'rgba(255,255,255,0.35)' }}>
              +{patient.conditions.length - 3}
            </span>
          )}
        </div>
      )}
    </div>
  );
}

