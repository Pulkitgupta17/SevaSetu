import { format } from 'date-fns';
import { User, Calendar, FileText, AlertCircle } from 'lucide-react';
import { StatusBadge } from './StatusBadge';
import type { PatientCase } from '../types';

interface PatientCaseCardProps {
  patientCase: PatientCase;
  onClick: () => void;
}

export function PatientCaseCard({ patientCase, onClick }: PatientCaseCardProps) {
  const { patient, documents, eligibleBenefits, status, lastUpdated } = patientCase;
  
  // Safe defaults for undefined properties
  const benefitCount = eligibleBenefits?.length || 0;
  const location = patient?.village || patient?.location || 'N/A';

  return (
    <div
      onClick={onClick}
      className="bg-white rounded-lg shadow hover:shadow-md transition-shadow cursor-pointer p-6"
    >
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-start gap-4">
          {/* Avatar */}
          <div className="w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center">
            <User className="w-6 h-6 text-blue-600" />
          </div>

          {/* Patient Info */}
          <div>
            <h3 className="text-lg font-semibold text-gray-900">{patient?.name || 'Unknown'}</h3>
            <p className="text-sm text-gray-600">ABHA ID: {patient?.abhaId || 'N/A'}</p>
            <div className="flex items-center gap-4 mt-2 text-sm text-gray-500">
              <span>{patient?.age || '—'} years</span>
              <span>•</span>
              <span>{patient?.gender || '—'}</span>
              <span>•</span>
              <span>{location}</span>
            </div>
          </div>
        </div>

        {/* Status Badge */}
        <StatusBadge status={status} />
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4 pt-4 border-t border-gray-200">
        <div className="flex items-center gap-2">
          <FileText className="w-4 h-4 text-gray-400" />
          <div>
            <p className="text-sm font-medium text-gray-900">{documents?.length || 0}</p>
            <p className="text-xs text-gray-500">Documents</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-gray-400" />
          <div>
            <p className="text-sm font-medium text-gray-900">{benefitCount}</p>
            <p className="text-xs text-gray-500">Benefits</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Calendar className="w-4 h-4 text-gray-400" />
          <div>
            <p className="text-sm font-medium text-gray-900">
              {format(new Date(lastUpdated || new Date()), 'MMM d')}
            </p>
            <p className="text-xs text-gray-500">Last Updated</p>
          </div>
        </div>
      </div>

      {/* Conditions Preview */}
      {patient.conditions && patient.conditions.length > 0 && (
        <div className="mt-4 pt-4 border-t border-gray-200">
          <p className="text-xs text-gray-500 mb-2">Conditions:</p>
          <div className="flex flex-wrap gap-2">
            {patient.conditions.slice(0, 3).map((condition, idx) => (
              <span
                key={idx}
                className="px-2 py-1 bg-red-50 text-red-700 text-xs rounded-full"
              >
                {condition}
              </span>
            ))}
            {patient.conditions.length > 3 && (
              <span className="px-2 py-1 bg-gray-100 text-gray-600 text-xs rounded-full">
                +{patient.conditions.length - 3} more
              </span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
