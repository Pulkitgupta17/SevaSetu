/**
 * Demonstration of enhanced document validation features
 * 
 * This file showcases the new validation capabilities:
 * 1. Document type-specific validation rules
 * 2. Enhanced quality scoring algorithm
 * 3. Image quality checks (resolution, clarity)
 * 4. PDF page count validation
 * 5. Document orientation detection
 */

import { DocumentType } from '../types/document';

// Document type-specific validation rules
export const DOCUMENT_TYPE_RULES = {
  prescription: {
    minResolution: { width: 800, height: 600 },
    maxPages: 3,
    preferredFormats: ['image/jpeg', 'image/png', 'application/pdf'],
    minQualityScore: 60,
    description: 'Prescriptions typically require moderate resolution and quality'
  },
  discharge_summary: {
    minResolution: { width: 1000, height: 800 },
    maxPages: 10,
    preferredFormats: ['application/pdf', 'image/jpeg', 'image/png'],
    minQualityScore: 70,
    description: 'Discharge summaries need higher quality for detailed medical information'
  },
  lab_report: {
    minResolution: { width: 1200, height: 900 },
    maxPages: 5,
    preferredFormats: ['application/pdf', 'image/jpeg', 'image/png'],
    minQualityScore: 75,
    description: 'Lab reports require highest quality for accurate reading of test values'
  }
};

/**
 * Example validation scenarios
 */
export const validationExamples = {
  // Good quality prescription image
  goodPrescription: {
    documentType: 'prescription' as DocumentType,
    mimeType: 'image/jpeg',
    fileSize: 500 * 1024, // 500KB
    imageQuality: {
      width: 1200,
      height: 1600,
      clarity: 75,
      orientation: 'portrait' as const
    },
    expectedScore: '~90-95 (high quality, good resolution, portrait orientation)'
  },

  // Low quality prescription
  lowQualityPrescription: {
    documentType: 'prescription' as DocumentType,
    mimeType: 'image/jpeg',
    fileSize: 80 * 1024, // 80KB
    imageQuality: {
      width: 640,
      height: 480,
      clarity: 25,
      orientation: 'landscape' as const
    },
    expectedScore: '~30-40 (low resolution, poor clarity, small file)'
  },

  // Good quality discharge summary PDF
  goodDischargeSummary: {
    documentType: 'discharge_summary' as DocumentType,
    mimeType: 'application/pdf',
    fileSize: 2 * 1024 * 1024, // 2MB
    pdfQuality: {
      pageCount: 5,
      avgPageSize: 400 * 1024 // 400KB per page
    },
    expectedScore: '~95-100 (PDF format, good page size, within page limit)'
  },

  // Oversized lab report
  oversizedLabReport: {
    documentType: 'lab_report' as DocumentType,
    mimeType: 'application/pdf',
    fileSize: 3 * 1024 * 1024, // 3MB
    pdfQuality: {
      pageCount: 8, // Exceeds maxPages of 5
      avgPageSize: 375 * 1024
    },
    expectedScore: '~70-75 (exceeds page limit, penalty applied)'
  },

  // High resolution lab report image
  highResLabReport: {
    documentType: 'lab_report' as DocumentType,
    mimeType: 'image/png',
    fileSize: 1.5 * 1024 * 1024, // 1.5MB
    imageQuality: {
      width: 2400,
      height: 3200,
      clarity: 85,
      orientation: 'portrait' as const
    },
    expectedScore: '~95-100 (excellent resolution, high clarity, portrait)'
  }
};

/**
 * Quality scoring factors explained:
 * 
 * Base Score: 100 points
 * 
 * Penalties:
 * - File size < 50KB: -30 points
 * - File size < 100KB (images): -20 points
 * - Non-preferred format: -10 points
 * - Less preferred format: -5 points per position
 * - Resolution below minimum: up to -30 points (proportional)
 * - PDF pages exceed limit: -5 points per extra page (max -20)
 * - Low PDF page size (<100KB): -15 points
 * 
 * Bonuses:
 * - Portrait orientation: +5 points
 * - High PDF page size (>500KB): +5 points
 * 
 * Clarity Integration:
 * - Final score = 70% base score + 30% clarity score
 * 
 * Validation Thresholds:
 * - Prescription: minimum 60 points
 * - Discharge Summary: minimum 70 points
 * - Lab Report: minimum 75 points
 */

console.log('Enhanced Document Validation Features:');
console.log('======================================\n');

Object.entries(DOCUMENT_TYPE_RULES).forEach(([type, rules]) => {
  console.log(`${type.toUpperCase()}:`);
  console.log(`  Min Resolution: ${rules.minResolution.width}x${rules.minResolution.height}`);
  console.log(`  Max Pages: ${rules.maxPages}`);
  console.log(`  Min Quality Score: ${rules.minQualityScore}`);
  console.log(`  Preferred Formats: ${rules.preferredFormats.join(', ')}`);
  console.log(`  ${rules.description}\n`);
});
