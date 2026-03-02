import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, FileText, Heart, Download, Volume2 } from 'lucide-react';
import { format } from 'date-fns';
import { apiService } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

export function PatientDetail() {
  const { patientId } = useParams<{ patientId: string }>();
  const navigate = useNavigate();

  const { data: patientCase, isLoading } = useQuery({
    queryKey: ['patient-case', patientId],
    queryFn: () => apiService.getPatientCase(patientId!),
    enabled: !!patientId
  });

  if (isLoading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading patient details...</p>
        </div>
      </div>
    );
  }

  if (!patientCase) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center py-12">
          <p className="text-gray-600">Patient case not found</p>
        </div>
      </div>
    );
  }

  const { patient, documents, benefits, status, lastUpdated } = patientCase;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Back Button */}
      <button
        onClick={() => navigate('/')}
        className="flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-6"
      >
        <ArrowLeft className="w-5 h-5" />
        Back to Dashboard
      </button>

      {/* Patient Header */}
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <div className="flex items-start justify-between mb-4">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 mb-2">{patient.name}</h1>
            <div className="flex items-center gap-4 text-sm text-gray-600">
              <span>ABHA ID: {patient.abhaId}</span>
              <span>•</span>
              <span>{patient.age} years</span>
              <span>•</span>
              <span>{patient.gender}</span>
              <span>•</span>
              <span>{patient.location}</span>
            </div>
          </div>
          <StatusBadge status={status} />
        </div>

        {patient.conditions && patient.conditions.length > 0 && (
          <div className="mt-4 pt-4 border-t border-gray-200">
            <h3 className="text-sm font-medium text-gray-700 mb-2">Medical Conditions</h3>
            <div className="flex flex-wrap gap-2">
              {patient.conditions.map((condition, idx) => (
                <span
                  key={idx}
                  className="px-3 py-1 bg-red-50 text-red-700 text-sm rounded-full"
                >
                  {condition}
                </span>
              ))}
            </div>
          </div>
        )}

        <div className="mt-4 text-xs text-gray-500">
          Last updated: {format(new Date(lastUpdated), 'PPpp')}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Documents Section */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <FileText className="w-5 h-5" />
            Medical Documents ({documents.length})
          </h2>
          
          {documents.length === 0 ? (
            <p className="text-gray-500 text-sm">No documents uploaded yet</p>
          ) : (
            <div className="space-y-3">
              {documents.map((doc) => (
                <div
                  key={doc.documentId}
                  className="border border-gray-200 rounded-lg p-4 hover:border-blue-300 transition-colors"
                >
                  <div className="flex items-start justify-between mb-2">
                    <div>
                      <h4 className="font-medium text-gray-900">{doc.type}</h4>
                      <p className="text-xs text-gray-500">
                        {format(new Date(doc.uploadedAt), 'PPp')}
                      </p>
                    </div>
                    <button
                      onClick={() => window.open(doc.s3Url, '_blank')}
                      className="p-2 text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
                      title="Download"
                    >
                      <Download className="w-4 h-4" />
                    </button>
                  </div>

                  {doc.extractedData && (
                    <div className="mt-3 pt-3 border-t border-gray-100">
                      <p className="text-xs text-gray-500 mb-2">Extracted Information:</p>
                      <div className="space-y-1">
                        {doc.extractedData.conditions && doc.extractedData.conditions.length > 0 && (
                          <div className="flex flex-wrap gap-1">
                            {doc.extractedData.conditions.map((condition, idx) => (
                              <span
                                key={idx}
                                className="px-2 py-0.5 bg-red-50 text-red-600 text-xs rounded"
                              >
                                {condition}
                              </span>
                            ))}
                          </div>
                        )}
                        {doc.extractedData.medications && doc.extractedData.medications.length > 0 && (
                          <div className="flex flex-wrap gap-1">
                            {doc.extractedData.medications.map((med, idx) => (
                              <span
                                key={idx}
                                className="px-2 py-0.5 bg-blue-50 text-blue-600 text-xs rounded"
                              >
                                {med}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Benefits Section */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Heart className="w-5 h-5" />
            Matched Benefits ({benefits.matched.length})
          </h2>

          {benefits.matched.length === 0 ? (
            <p className="text-gray-500 text-sm">No benefits matched yet</p>
          ) : (
            <div className="space-y-3">
              {benefits.matched.map((benefit) => (
                <div
                  key={benefit.benefitId}
                  className="border border-gray-200 rounded-lg p-4 hover:border-green-300 transition-colors"
                >
                  <div className="flex items-start justify-between mb-2">
                    <div>
                      <h4 className="font-medium text-gray-900">{benefit.name}</h4>
                      <p className="text-sm text-gray-600 mt-1">{benefit.description}</p>
                    </div>
                    <span className="px-2 py-1 bg-green-100 text-green-700 text-xs rounded-full font-medium">
                      {Math.round(benefit.matchScore * 100)}% match
                    </span>
                  </div>

                  <div className="mt-3 pt-3 border-t border-gray-100">
                    <div className="grid grid-cols-2 gap-2 text-xs">
                      <div>
                        <span className="text-gray-500">Provider:</span>
                        <span className="ml-1 text-gray-900">{benefit.provider}</span>
                      </div>
                      <div>
                        <span className="text-gray-500">Coverage:</span>
                        <span className="ml-1 text-gray-900">{benefit.coverageAmount}</span>
                      </div>
                    </div>

                    {benefit.eligibilityCriteria && benefit.eligibilityCriteria.length > 0 && (
                      <div className="mt-2">
                        <p className="text-gray-500 mb-1">Eligibility:</p>
                        <ul className="list-disc list-inside text-gray-700 space-y-0.5">
                          {benefit.eligibilityCriteria.map((criteria, idx) => (
                            <li key={idx}>{criteria}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {benefit.voiceExplanation && (
                      <button
                        onClick={() => {
                          // Play voice explanation
                          const audio = new Audio(benefit.voiceExplanation);
                          audio.play();
                        }}
                        className="mt-3 flex items-center gap-2 px-3 py-1.5 bg-blue-50 text-blue-600 rounded-lg hover:bg-blue-100 transition-colors text-sm"
                      >
                        <Volume2 className="w-4 h-4" />
                        Play Explanation
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
