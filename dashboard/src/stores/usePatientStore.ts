/**
 * Patient Store - Zustand state management
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { PatientCase, Patient, SyncStatus } from '../types';

interface PatientStore {
  cases: PatientCase[];
  selectedCase: PatientCase | null;
  syncStatus: SyncStatus;
  isLoading: boolean;
  error: string | null;

  // Actions
  setCases: (cases: PatientCase[]) => void;
  addCase: (patientCase: PatientCase) => void;
  updateCase: (patientId: string, updates: Partial<PatientCase>) => void;
  selectCase: (patientCase: PatientCase | null) => void;
  setSyncStatus: (status: Partial<SyncStatus>) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  clearError: () => void;

  // Computed
  getCase: (patientId: string) => PatientCase | undefined;
  getProcessingCases: () => PatientCase[];
  getCompletedCases: () => PatientCase[];
  getAttentionCases: () => PatientCase[];
}

export const usePatientStore = create<PatientStore>()(
  persist(
    (set, get) => ({
      cases: [],
      selectedCase: null,
      syncStatus: {
        pendingUploads: 0,
        pendingUpdates: 0,
        isOnline: navigator.onLine
      },
      isLoading: false,
      error: null,

      setCases: (cases) => set({ cases }),

      addCase: (patientCase) =>
        set((state) => ({
          cases: [...state.cases, patientCase]
        })),

      updateCase: (patientId, updates) =>
        set((state) => ({
          cases: state.cases.map((c) =>
            c.patientId === patientId ? { ...c, ...updates } : c
          ),
          selectedCase:
            state.selectedCase?.patientId === patientId
              ? { ...state.selectedCase, ...updates }
              : state.selectedCase
        })),

      selectCase: (patientCase) => set({ selectedCase: patientCase }),

      setSyncStatus: (status) =>
        set((state) => ({
          syncStatus: { ...state.syncStatus, ...status }
        })),

      setLoading: (loading) => set({ isLoading: loading }),

      setError: (error) => set({ error }),

      clearError: () => set({ error: null }),

      getCase: (patientId) => get().cases.find((c) => c.patientId === patientId),

      getProcessingCases: () =>
        get().cases.filter((c) => c.status === 'processing'),

      getCompletedCases: () =>
        get().cases.filter((c) => c.status === 'completed'),

      getAttentionCases: () =>
        get().cases.filter((c) => c.status === 'requires_attention')
    }),
    {
      name: 'patient-store',
      partialize: (state) => ({
        cases: state.cases,
        syncStatus: state.syncStatus
      })
    }
  )
);

// Network status listener
if (typeof window !== 'undefined') {
  window.addEventListener('online', () => {
    usePatientStore.getState().setSyncStatus({ isOnline: true });
  });

  window.addEventListener('offline', () => {
    usePatientStore.getState().setSyncStatus({ isOnline: false });
  });
}
