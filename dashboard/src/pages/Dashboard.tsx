import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Search, Upload, Wifi, WifiOff } from 'lucide-react';
import { apiService } from '../services/api';
import { usePatientStore } from '../stores/usePatientStore';
import { PatientCaseCard } from '../components/PatientCaseCard';
import { StatusBadge } from '../components/StatusBadge';
import type { PatientCase } from '../types';

export function Dashboard() {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');
  const [filterStatus, setFilterStatus] = useState<'all' | 'processing' | 'completed' | 'attention'>('all');
  
  const { cases, setCases, syncStatus, isLoading, setLoading } = usePatientStore();

  // Fetch patient cases
  const { data: fetchedCases, isLoading: isFetching } = useQuery({
    queryKey: ['patient-cases'],
    queryFn: () => apiService.getPatientCases(),
    refetchInterval: 30000, // Refetch every 30 seconds
    enabled: syncStatus.isOnline
  });

  useEffect(() => {
    if (fetchedCases) {
      setCases(fetchedCases);
    }
  }, [fetchedCases, setCases]);

  // Filter cases
  const filteredCases = cases.filter((c) => {
    // Safe null checks
    if (!c.patient) return false;
    
    const matchesSearch = c.patient.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.patient.abhaId.includes(searchQuery);
    
    const matchesFilter = filterStatus === 'all' || 
      (filterStatus === 'processing' && c.status === 'processing') ||
      (filterStatus === 'completed' && c.status === 'completed') ||
      (filterStatus === 'attention' && c.status === 'requires_attention');

    return matchesSearch && matchesFilter;
  });

  const stats = {
    total: cases.length,
    processing: cases.filter(c => c.status === 'processing').length,
    completed: cases.filter(c => c.status === 'completed').length,
    attention: cases.filter(c => c.status === 'requires_attention').length
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          <h1 className="text-3xl font-bold text-gray-900">Patient Cases</h1>
          <div className="flex items-center gap-4">
            {/* Online/Offline Indicator */}
            <div className="flex items-center gap-2">
              {syncStatus.isOnline ? (
                <>
                  <Wifi className="w-5 h-5 text-green-600" />
                  <span className="text-sm text-green-600">Online</span>
                </>
              ) : (
                <>
                  <WifiOff className="w-5 h-5 text-orange-600" />
                  <span className="text-sm text-orange-600">Offline</span>
                </>
              )}
            </div>
            
            {/* Upload Button */}
            <button
              onClick={() => navigate('/upload')}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
            >
              <Upload className="w-5 h-5" />
              Upload Document
            </button>
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-4 gap-4">
          <div className="bg-white p-4 rounded-lg shadow">
            <div className="text-2xl font-bold text-gray-900">{stats.total}</div>
            <div className="text-sm text-gray-600">Total Cases</div>
          </div>
          <div className="bg-white p-4 rounded-lg shadow">
            <div className="text-2xl font-bold text-blue-600">{stats.processing}</div>
            <div className="text-sm text-gray-600">Processing</div>
          </div>
          <div className="bg-white p-4 rounded-lg shadow">
            <div className="text-2xl font-bold text-green-600">{stats.completed}</div>
            <div className="text-sm text-gray-600">Completed</div>
          </div>
          <div className="bg-white p-4 rounded-lg shadow">
            <div className="text-2xl font-bold text-orange-600">{stats.attention}</div>
            <div className="text-sm text-gray-600">Needs Attention</div>
          </div>
        </div>
      </div>

      {/* Search and Filter */}
      <div className="mb-6 flex gap-4">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
          <input
            type="text"
            placeholder="Search by name or ABHA ID..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>
        
        <div className="flex gap-2">
          {(['all', 'processing', 'completed', 'attention'] as const).map((status) => (
            <button
              key={status}
              onClick={() => setFilterStatus(status)}
              className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                filterStatus === status
                  ? 'bg-blue-600 text-white'
                  : 'bg-white text-gray-700 hover:bg-gray-50'
              }`}
            >
              {status.charAt(0).toUpperCase() + status.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Cases List */}
      {isFetching && cases.length === 0 ? (
        <div className="text-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading cases...</p>
        </div>
      ) : filteredCases.length === 0 ? (
        <div className="text-center py-12 bg-white rounded-lg shadow">
          <p className="text-gray-600">No cases found</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {filteredCases.map((patientCase) => (
            <PatientCaseCard
              key={patientCase.patientId}
              patientCase={patientCase}
              onClick={() => navigate(`/patients/${patientCase.patientId}`)}
            />
          ))}
        </div>
      )}

      {/* Pending Sync Indicator */}
      {!syncStatus.isOnline && (syncStatus.pendingUploads > 0 || syncStatus.pendingUpdates > 0) && (
        <div className="fixed bottom-4 right-4 bg-orange-100 border border-orange-300 rounded-lg p-4 shadow-lg">
          <p className="text-sm font-medium text-orange-900">
            Pending sync: {syncStatus.pendingUploads} uploads, {syncStatus.pendingUpdates} updates
          </p>
          <p className="text-xs text-orange-700 mt-1">
            Will sync when online
          </p>
        </div>
      )}
    </div>
  );
}
