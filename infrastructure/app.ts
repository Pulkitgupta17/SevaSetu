#!/usr/bin/env node
import 'source-map-support/register';
import * as cdk from 'aws-cdk-lib';
import { DocumentIngestionStack } from './stacks/document-ingestion-stack';
import { OpenSearchStack } from './stacks/opensearch-stack';
import { DynamoDBStack } from './stacks/dynamodb-stack';

const app = new cdk.App();

// Get environment from context or default to 'dev'
const environment = app.node.tryGetContext('environment') || 'dev';

// Validate environment
if (!['dev', 'staging', 'prod'].includes(environment)) {
  throw new Error(`Invalid environment: ${environment}. Must be one of: dev, staging, prod`);
}

const env = {
  account: process.env.CDK_DEFAULT_ACCOUNT,
  region: process.env.CDK_DEFAULT_REGION || 'ap-south-1', // Mumbai region for India
};

// Create Document Ingestion Stack
new DocumentIngestionStack(app, `SevasetuDocumentIngestionStack-${environment}`, {
  environment: environment as 'dev' | 'staging' | 'prod',
  env,
  description: `SevaSetu Document Ingestion Service - ${environment} environment`
});

// Create DynamoDB Stack (patients, cases, documents tables + audio S3 bucket)
new DynamoDBStack(app, `SevasetuDynamoDBStack-${environment}`, {
  environment: environment as 'dev' | 'staging' | 'prod',
  env,
  description: `SevaSetu DynamoDB Tables & Audio Storage - ${environment} environment`
});

// Create OpenSearch Stack for PM-JAY Benefit Registry (optional — keeps mock mode until deployed)
new OpenSearchStack(app, `SevasetuOpenSearchStack-${environment}`, {
  environment: environment as 'dev' | 'staging' | 'prod',
  env,
  description: `SevaSetu OpenSearch Benefit Registry - ${environment} environment`
});

app.synth();
