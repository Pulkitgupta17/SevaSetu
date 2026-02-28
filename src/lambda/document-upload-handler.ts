import { S3Event, Context, S3Handler } from 'aws-lambda';
import { S3Client, GetObjectCommand, HeadObjectCommand } from '@aws-sdk/client-s3';
import { EventBridgeClient, PutEventsCommand } from '@aws-sdk/client-eventbridge';
import { DocumentValidation, DocumentMetadata, DocumentProcessingEvent, DocumentType } from '../types/document';
import * as crypto from 'crypto';
import sharp from 'sharp';

const s3Client = new S3Client({});
const eventBridgeClient = new EventBridgeClient({});

const EVENT_BUS_NAME = process.env.EVENT_BUS_NAME || 'sevasetu-event-bus';
const SUPPORTED_MIME_TYPES = [
  'image/jpeg',
  'image/png',
  'image/jpg',
  'application/pdf'
];

// Document type-specific validation rules
const DOCUMENT_TYPE_RULES = {
  prescription: {
    minResolution: { width: 800, height: 600 },
    maxPages: 3,
    preferredFormats: ['image/jpeg', 'image/png', 'application/pdf'],
    minQualityScore: 60
  },
  discharge_summary: {
    minResolution: { width: 1000, height: 800 },
    maxPages: 10,
    preferredFormats: ['application/pdf', 'image/jpeg', 'image/png'],
    minQualityScore: 70
  },
  lab_report: {
    minResolution: { width: 1200, height: 900 },
    maxPages: 5,
    preferredFormats: ['application/pdf', 'image/jpeg', 'image/png'],
    minQualityScore: 75
  }
};

/**
 * Analyzes image quality including resolution and clarity
 */
async function analyzeImageQuality(
  bucket: string,
  key: string
): Promise<{ width: number; height: number; clarity: number; orientation: 'portrait' | 'landscape' | 'square' }> {
  try {
    const getCommand = new GetObjectCommand({ Bucket: bucket, Key: key });
    const response = await s3Client.send(getCommand);
    
    if (!response.Body) {
      throw new Error('Empty response body');
    }

    // Convert stream to buffer
    const chunks: Uint8Array[] = [];
    for await (const chunk of response.Body as any) {
      chunks.push(chunk);
    }
    const buffer = Buffer.concat(chunks);

    // Analyze image with sharp
    const image = sharp(buffer);
    const metadata = await image.metadata();
    const stats = await image.stats();

    const width = metadata.width || 0;
    const height = metadata.height || 0;

    // Determine orientation
    let orientation: 'portrait' | 'landscape' | 'square' = 'square';
    if (width > height * 1.1) {
      orientation = 'landscape';
    } else if (height > width * 1.1) {
      orientation = 'portrait';
    }

    // Calculate clarity score based on image statistics
    // Higher standard deviation in pixel values indicates better clarity
    const channelStdDevs = stats.channels.map((ch: any) => ch.stdev);
    const avgStdDev = channelStdDevs.reduce((a: number, b: number) => a + b, 0) / channelStdDevs.length;
    
    // Normalize clarity score to 0-100 range
    // Typical std dev ranges from 0-80 for medical documents
    const clarity = Math.min(100, (avgStdDev / 80) * 100);

    return { width, height, clarity, orientation };
  } catch (error) {
    console.error('Error analyzing image quality:', error);
    // Return default values on error
    return { width: 0, height: 0, clarity: 0, orientation: 'square' };
  }
}

/**
 * Analyzes PDF document properties
 */
async function analyzePDFQuality(
  bucket: string,
  key: string,
  fileSize: number
): Promise<{ pageCount: number; avgPageSize: number }> {
  try {
    const getCommand = new GetObjectCommand({ Bucket: bucket, Key: key });
    const response = await s3Client.send(getCommand);
    
    if (!response.Body) {
      throw new Error('Empty response body');
    }

    // Convert stream to buffer
    const chunks: Uint8Array[] = [];
    for await (const chunk of response.Body as any) {
      chunks.push(chunk);
    }
    const buffer = Buffer.concat(chunks);

    // Count PDF pages by looking for page objects
    // This is a simple heuristic - in production, use a proper PDF library
    const pdfString = buffer.toString('latin1');
    const pageMatches = pdfString.match(/\/Type\s*\/Page[^s]/g);
    const pageCount = pageMatches ? pageMatches.length : Math.ceil(fileSize / (200 * 1024));

    const avgPageSize = pageCount > 0 ? fileSize / pageCount : fileSize;

    return { pageCount, avgPageSize };
  } catch (error) {
    console.error('Error analyzing PDF:', error);
    // Fallback to size-based estimation
    const estimatedPages = Math.ceil(fileSize / (200 * 1024));
    return { pageCount: estimatedPages, avgPageSize: fileSize / estimatedPages };
  }
}

/**
 * Calculates enhanced quality score based on document characteristics
 */
function calculateQualityScore(
  documentType: DocumentType,
  mimeType: string,
  fileSize: number,
  imageQuality?: { width: number; height: number; clarity: number; orientation: string },
  pdfQuality?: { pageCount: number; avgPageSize: number }
): number {
  const rules = DOCUMENT_TYPE_RULES[documentType];
  let score = 100;

  // Check file size
  if (fileSize < 50 * 1024) {
    score -= 30; // Very small file, likely low quality
  } else if (fileSize < 100 * 1024 && mimeType.startsWith('image/')) {
    score -= 20; // Small image file
  }

  // Check format preference
  const formatIndex = rules.preferredFormats.indexOf(mimeType);
  if (formatIndex === -1) {
    score -= 10; // Not in preferred formats
  } else if (formatIndex > 0) {
    score -= 5 * formatIndex; // Penalize less preferred formats
  }

  // Image-specific quality checks
  if (imageQuality && mimeType.startsWith('image/')) {
    const { width, height, clarity, orientation } = imageQuality;

    // Check resolution
    if (width < rules.minResolution.width || height < rules.minResolution.height) {
      const widthRatio = width / rules.minResolution.width;
      const heightRatio = height / rules.minResolution.height;
      const minRatio = Math.min(widthRatio, heightRatio);
      score -= Math.round((1 - minRatio) * 30); // Up to 30 points penalty
    }

    // Factor in clarity
    score = score * 0.7 + clarity * 0.3; // 70% base score, 30% clarity

    // Orientation bonus for portrait documents (typical for medical docs)
    if (orientation === 'portrait') {
      score += 5;
    }
  }

  // PDF-specific quality checks
  if (pdfQuality && mimeType === 'application/pdf') {
    const { pageCount, avgPageSize } = pdfQuality;

    // Check page count
    if (pageCount > rules.maxPages) {
      score -= Math.min(20, (pageCount - rules.maxPages) * 5);
    }

    // Check average page size (quality indicator)
    if (avgPageSize < 100 * 1024) {
      score -= 15; // Low quality PDF pages
    } else if (avgPageSize > 500 * 1024) {
      score += 5; // High quality PDF pages
    }
  }

  return Math.max(0, Math.min(100, Math.round(score)));
}

/**
 * Validates uploaded document format and quality with type-specific rules
 */
async function validateDocument(
  bucket: string,
  key: string,
  documentType: DocumentType
): Promise<DocumentValidation> {
  try {
    const headCommand = new HeadObjectCommand({ Bucket: bucket, Key: key });
    const headResponse = await s3Client.send(headCommand);

    const mimeType = headResponse.ContentType || '';
    const fileSize = headResponse.ContentLength || 0;

    const errors: string[] = [];
    const rules = DOCUMENT_TYPE_RULES[documentType];

    // Validate MIME type
    if (!SUPPORTED_MIME_TYPES.includes(mimeType)) {
      errors.push(`Unsupported file format: ${mimeType}. Supported formats: JPEG, PNG, PDF`);
    }

    // Validate file size (max 10MB)
    const maxSize = 10 * 1024 * 1024;
    if (fileSize > maxSize) {
      errors.push(`File size ${fileSize} bytes exceeds maximum allowed size of ${maxSize} bytes`);
    }

    if (fileSize === 0) {
      errors.push('File is empty');
    }

    // If basic validation fails, return early
    if (errors.length > 0) {
      return {
        isValid: false,
        documentFormat: mimeType,
        estimatedPages: 0,
        qualityScore: 0,
        errors
      };
    }

    let imageQuality: { width: number; height: number; clarity: number; orientation: 'portrait' | 'landscape' | 'square' } | undefined;
    let pdfQuality: { pageCount: number; avgPageSize: number } | undefined;
    let estimatedPages = 1;

    // Perform type-specific analysis
    if (mimeType.startsWith('image/')) {
      imageQuality = await analyzeImageQuality(bucket, key);
      estimatedPages = 1;

      // Validate resolution
      if (imageQuality.width < rules.minResolution.width || imageQuality.height < rules.minResolution.height) {
        errors.push(
          `Image resolution ${imageQuality.width}x${imageQuality.height} is below minimum required ` +
          `${rules.minResolution.width}x${rules.minResolution.height} for ${documentType}`
        );
      }

      // Check clarity
      if (imageQuality.clarity < 30) {
        errors.push('Image clarity is too low. Please upload a clearer image.');
      }
    } else if (mimeType === 'application/pdf') {
      pdfQuality = await analyzePDFQuality(bucket, key, fileSize);
      estimatedPages = pdfQuality.pageCount;

      // Validate page count
      if (pdfQuality.pageCount > rules.maxPages) {
        errors.push(
          `PDF has ${pdfQuality.pageCount} pages, exceeding maximum of ${rules.maxPages} for ${documentType}`
        );
      }

      if (pdfQuality.pageCount === 0) {
        errors.push('PDF appears to be empty or corrupted');
      }
    }

    // Calculate enhanced quality score
    const qualityScore = calculateQualityScore(
      documentType,
      mimeType,
      fileSize,
      imageQuality,
      pdfQuality
    );

    // Check if quality meets minimum threshold
    if (qualityScore < rules.minQualityScore) {
      errors.push(
        `Document quality score ${qualityScore} is below minimum required ${rules.minQualityScore} for ${documentType}`
      );
    }

    return {
      isValid: errors.length === 0,
      documentFormat: mimeType,
      estimatedPages,
      qualityScore,
      errors: errors.length > 0 ? errors : undefined
    };
  } catch (error) {
    console.error('Error validating document:', error);
    return {
      isValid: false,
      documentFormat: 'unknown',
      estimatedPages: 0,
      qualityScore: 0,
      errors: [`Validation error: ${error instanceof Error ? error.message : 'Unknown error'}`]
    };
  }
}

/**
 * Extracts metadata from S3 object
 */
async function extractMetadata(
  bucket: string,
  key: string
): Promise<DocumentMetadata> {
  const headCommand = new HeadObjectCommand({ Bucket: bucket, Key: key });
  const headResponse = await s3Client.send(headCommand);

  // Extract filename from key
  const fileName = key.split('/').pop() || key;

  // Calculate checksum from ETag (MD5 for single-part uploads)
  const checksum = headResponse.ETag?.replace(/"/g, '') || '';

  return {
    fileName,
    fileSize: headResponse.ContentLength || 0,
    mimeType: headResponse.ContentType || 'application/octet-stream',
    uploadTimestamp: headResponse.LastModified || new Date(),
    checksum
  };
}

/**
 * Parses document metadata from S3 key structure
 * Expected format: uploads/{patientId}/{documentType}/{documentId}/{filename}
 */
function parseS3Key(key: string): { patientId: string; documentType: DocumentType; documentId: string } | null {
  const parts = key.split('/');
  
  if (parts.length < 4 || parts[0] !== 'uploads') {
    return null;
  }

  const patientId = parts[1];
  const documentType = parts[2] as DocumentType;
  const documentId = parts[3];

  // Validate document type
  const validTypes: DocumentType[] = ['prescription', 'discharge_summary', 'lab_report'];
  if (!validTypes.includes(documentType)) {
    return null;
  }

  return { patientId, documentType, documentId };
}

/**
 * Publishes document processing event to EventBridge
 */
async function publishProcessingEvent(
  event: DocumentProcessingEvent
): Promise<void> {
  const putEventsCommand = new PutEventsCommand({
    Entries: [
      {
        Source: 'sevasetu.document-ingestion',
        DetailType: 'document.uploaded',
        Detail: JSON.stringify(event),
        EventBusName: EVENT_BUS_NAME,
        Time: new Date()
      }
    ]
  });

  try {
    const response = await eventBridgeClient.send(putEventsCommand);
    
    if (response.FailedEntryCount && response.FailedEntryCount > 0) {
      console.error('Failed to publish event:', response.Entries);
      throw new Error('Failed to publish processing event to EventBridge');
    }

    console.log('Successfully published processing event:', event.documentId);
  } catch (error) {
    console.error('Error publishing to EventBridge:', error);
    throw error;
  }
}

/**
 * Lambda handler for S3 document upload events
 */
export const handler: S3Handler = async (event: S3Event, context: Context): Promise<void> => {
  console.log('Processing S3 event:', JSON.stringify(event, null, 2));

  for (const record of event.Records) {
    const bucket = record.s3.bucket.name;
    const key = decodeURIComponent(record.s3.object.key.replace(/\+/g, ' '));

    console.log(`Processing document: s3://${bucket}/${key}`);

    try {
      // Parse S3 key to extract metadata
      const keyMetadata = parseS3Key(key);
      if (!keyMetadata) {
        console.error(`Invalid S3 key format: ${key}. Expected: uploads/{patientId}/{documentType}/{documentId}/{filename}`);
        continue;
      }

      const { patientId, documentType, documentId } = keyMetadata;

      // Validate document with type-specific rules
      const validation = await validateDocument(bucket, key, documentType);
      
      if (!validation.isValid) {
        console.error(`Document validation failed for ${documentId}:`, validation.errors);
        // In production, you might want to publish a validation failure event
        continue;
      }

      console.log(`Document validation passed for ${documentId}. Quality score: ${validation.qualityScore}`);

      // Extract metadata
      const metadata = await extractMetadata(bucket, key);

      // Get uploader ID from S3 object metadata (set during upload)
      const headCommand = new HeadObjectCommand({ Bucket: bucket, Key: key });
      const headResponse = await s3Client.send(headCommand);
      const uploadedBy = headResponse.Metadata?.['uploaded-by'] || 'unknown';

      // Publish processing event to EventBridge
      const processingEvent: DocumentProcessingEvent = {
        eventType: 'document.uploaded',
        documentId,
        patientId,
        documentType,
        s3Bucket: bucket,
        s3Key: key,
        uploadedBy,
        timestamp: new Date().toISOString(),
        metadata
      };

      await publishProcessingEvent(processingEvent);

      console.log(`Successfully processed document ${documentId}`);
    } catch (error) {
      console.error(`Error processing document ${key}:`, error);
      // In production, implement dead-letter queue for failed processing
      throw error;
    }
  }
};
