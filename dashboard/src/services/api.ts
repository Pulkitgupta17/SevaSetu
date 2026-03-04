/**
 * API Service for SevaSetu Dashboard
 * Handles communication with backend services
 */

import axios, { AxiosInstance } from 'axios';
import type {
  PatientCase,
  ProcessedDocument,
  UploadResult,
  AudioContent,
  BenefitMatches,
  Patient
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

class APIService {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 30000
      // Don't set default Content-Type - let axios handle it based on data
    });

    // Add auth interceptor
    this.client.interceptors.request.use((config) => {
      const token = localStorage.getItem('auth_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      
      // Set Content-Type to JSON only if not FormData
      if (!(config.data instanceof FormData)) {
        config.headers['Content-Type'] = 'application/json';
      }
      
      return config;
    });

    // Add response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response?.status === 401) {
          // Handle unauthorized
          localStorage.removeItem('auth_token');
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    );
  }

  // Patient Management
  async getPatients(): Promise<Patient[]> {
    const response = await this.client.get('/patients');
    return response.data;
  }

  async getPatient(patientId: string): Promise<Patient> {
    const response = await this.client.get(`/patients/${patientId}`);
    return response.data;
  }

  async createPatient(patient: Omit<Patient, 'id'>): Promise<Patient> {
    const response = await this.client.post('/patients', patient);
    return response.data;
  }

  // Patient Cases
  async getPatientCases(): Promise<PatientCase[]> {
    const response = await this.client.get('/cases');
    return response.data;
  }

  async getPatientCase(patientId: string): Promise<PatientCase> {
    const response = await this.client.get(`/cases/${patientId}`);
    return response.data;
  }

  // Document Upload
  async uploadDocument(
    patientId: string,
    file: File,
    documentType: string,
    patientInfo?: { name?: string; age?: string; gender?: string; village?: string; occupation?: string }
  ): Promise<UploadResult> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('patientId', patientId);
    formData.append('documentType', documentType);
    if (patientInfo?.name) formData.append('patientName', patientInfo.name);
    if (patientInfo?.age) formData.append('patientAge', patientInfo.age);
    if (patientInfo?.gender) formData.append('patientGender', patientInfo.gender);
    if (patientInfo?.village) formData.append('patientVillage', patientInfo.village);
    if (patientInfo?.occupation) formData.append('patientOccupation', patientInfo.occupation);

    const response = await this.client.post('/documents/upload', formData);
    return response.data;
  }

  // Document Processing Status
  async getProcessingStatus(documentId: string): Promise<ProcessedDocument> {
    const response = await this.client.get(`/documents/${documentId}/status`);
    return response.data;
  }

  // Benefit Mapping
  async getBenefits(patientId: string): Promise<BenefitMatches> {
    const response = await this.client.get(`/benefits/${patientId}`);
    return response.data;
  }

  // Voice Explanation
  async generateVoiceExplanation(
    patientId: string,
    language: string
  ): Promise<AudioContent> {
    const response = await this.client.post('/voice/generate', {
      patientId,
      language
    });
    return response.data;
  }

  // Offline Sync
  async syncOfflineData(data: any): Promise<{ success: boolean; synced: number }> {
    const response = await this.client.post('/sync', data);
    return response.data;
  }

  // Search
  async searchPatients(query: string): Promise<Patient[]> {
    const response = await this.client.get('/patients/search', {
      params: { q: query }
    });
    return response.data;
  }
}

export const apiService = new APIService();
