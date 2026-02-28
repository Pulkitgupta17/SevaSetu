#!/usr/bin/env ts-node
/**
 * Test script for uploading documents to SevaSetu S3 bucket
 * 
 * Usage:
 *   ts-node scripts/upload-test-document.ts <file-path> <patient-id> <document-type> <asha-worker-id>
 * 
 * Example:
 *   ts-node scripts/upload-test-document.ts ./test-prescription.jpg ABHA-1234567890 prescription asha-worker-123
 */

import { S3Client, PutObjectCommand } from '@aws-sdk/client-s3';
import * as fs from 'fs';
import * as path from 'path';
import { randomUUID } from 'crypto';

const s3Client = new S3Client({});

interface UploadConfig {
  filePath: string;
  patientId: string;
  documentType: 'prescription' | 'discharge_summary' | 'lab_report';
  ashaWorkerId: string;
  bucketName?: string;
}

async function uploadDocument(config: UploadConfig): Promise<void> {
  const { filePath, patientId, documentType, ashaWorkerId, bucketName } = config;

  // Validate file exists
  if (!fs.existsSync(filePath)) {
    throw new Error(`File not found: ${filePath}`);
  }

  // Read file
  const fileBuffer = fs.readFileSync(filePath);
  const fileName = path.basename(filePath);
  const fileExt = path.extname(fileName).toLowerCase();

  // Determine MIME type
  const mimeTypes: { [key: string]: string } = {
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.pdf': 'application/pdf'
  };

  const contentType = mimeTypes[fileExt];
  if (!contentType) {
    throw new Error(`Unsupported file type: ${fileExt}. Supported: .jpg, .jpeg, .png, .pdf`);
  }

  // Generate document ID
  const documentId = randomUUID();

  // Construct S3 key
  const s3Key = `uploads/${patientId}/${documentType}/${documentId}/${fileName}`;

  // Get bucket name from environment or parameter
  const bucket = bucketName || process.env.DOCUMENT_BUCKET_NAME;
  if (!bucket) {
    throw new Error('Bucket name not provided. Set DOCUMENT_BUCKET_NAME environment variable or pass as parameter.');
  }

  console.log('Uploading document...');
  console.log(`  File: ${filePath}`);
  console.log(`  Size: ${fileBuffer.length} bytes`);
  console.log(`  Patient ID: ${patientId}`);
  console.log(`  Document Type: ${documentType}`);
  console.log(`  Document ID: ${documentId}`);
  console.log(`  ASHA Worker: ${ashaWorkerId}`);
  console.log(`  S3 Location: s3://${bucket}/${s3Key}`);

  try {
    await s3Client.send(new PutObjectCommand({
      Bucket: bucket,
      Key: s3Key,
      Body: fileBuffer,
      ContentType: contentType,
      Metadata: {
        'uploaded-by': ashaWorkerId,
        'patient-id': patientId,
        'document-type': documentType,
        'document-id': documentId
      },
      ServerSideEncryption: 'aws:kms'
    }));

    console.log('\n✓ Upload successful!');
    console.log(`\nDocument ID: ${documentId}`);
    console.log(`S3 URI: s3://${bucket}/${s3Key}`);
  } catch (error) {
    console.error('\n✗ Upload failed:', error);
    throw error;
  }
}

// CLI execution
if (require.main === module) {
  const args = process.argv.slice(2);

  if (args.length < 4) {
    console.error('Usage: ts-node upload-test-document.ts <file-path> <patient-id> <document-type> <asha-worker-id> [bucket-name]');
    console.error('\nDocument types: prescription, discharge_summary, lab_report');
    console.error('\nExample:');
    console.error('  ts-node upload-test-document.ts ./test.jpg ABHA-1234567890 prescription asha-worker-123');
    process.exit(1);
  }

  const [filePath, patientId, documentType, ashaWorkerId, bucketName] = args;

  // Validate document type
  const validTypes = ['prescription', 'discharge_summary', 'lab_report'];
  if (!validTypes.includes(documentType)) {
    console.error(`Invalid document type: ${documentType}`);
    console.error(`Valid types: ${validTypes.join(', ')}`);
    process.exit(1);
  }

  uploadDocument({
    filePath,
    patientId,
    documentType: documentType as any,
    ashaWorkerId,
    bucketName
  }).catch(error => {
    console.error('Error:', error.message);
    process.exit(1);
  });
}

export { uploadDocument };
