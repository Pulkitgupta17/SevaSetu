#!/usr/bin/env node
import 'source-map-support/register';
import * as cdk from 'aws-cdk-lib';
import { DocumentIngestionStack } from './stacks/document-ingestion-stack';
import { DynamoDBStack } from './stacks/dynamodb-stack';
import { ECRStack } from './stacks/ecr-stack';
import { AppRunnerStack } from './stacks/apprunner-stack';
import { FrontendStack } from './stacks/frontend-stack';

const app = new cdk.App();

// Get environment from context or default to 'dev'
const environment = app.node.tryGetContext('environment') || 'dev';

// Validate environment
if (!['dev', 'staging', 'prod'].includes(environment)) {
  throw new Error(`Invalid environment: ${environment}. Must be one of: dev, staging, prod`);
}

const env = {
  account: process.env.CDK_DEFAULT_ACCOUNT,
  region: process.env.CDK_DEFAULT_REGION || 'us-east-1',
};

// ── Existing Stacks (data layer) ──────────────────────────────────────────────

new DocumentIngestionStack(app, `SevasetuDocumentIngestionStack-${environment}`, {
  environment: environment as 'dev' | 'staging' | 'prod',
  env,
  description: `SevaSetu Document Ingestion Service - ${environment} environment`,
});

new DynamoDBStack(app, `SevasetuDynamoDBStack-${environment}`, {
  environment: environment as 'dev' | 'staging' | 'prod',
  env,
  description: `SevaSetu DynamoDB Tables & Audio Storage - ${environment} environment`,
});

// OpenSearch — NOT deployed (mock mode active, T3 instance incompatible with Multi-AZ standby).
// To deploy later: fix instance type in opensearch-stack.ts then uncomment.
// new OpenSearchStack(app, `SevasetuOpenSearchStack-${environment}`, {
//   environment: environment as 'dev' | 'staging' | 'prod',
//   env,
//   description: `SevaSetu OpenSearch Benefit Registry - ${environment} environment`,
// });

// ── Hosting Stacks (deploy in order: ECR → AppRunner → Frontend) ─────────────

// Step 1: Create ECR repository (deploy first, then push Docker image)
const ecrStack = new ECRStack(app, `SevasetuECRStack-${environment}`, {
  environment: environment as 'dev' | 'staging' | 'prod',
  env,
  description: `SevaSetu ECR Repository for backend Docker image - ${environment} environment`,
});

// Step 2: Deploy App Runner service (requires Docker image to be pushed to ECR first)
const accountId = process.env.CDK_DEFAULT_ACCOUNT;
const region = process.env.CDK_DEFAULT_REGION || 'us-east-1';

if (!accountId) {
  throw new Error('CDK_DEFAULT_ACCOUNT environment variable must be set. Run: cdk bootstrap');
}

const appRunnerStack = new AppRunnerStack(app, `SevasetuAppRunnerStack-${environment}`, {
  environment: environment as 'dev' | 'staging' | 'prod',
  env,
  description: `SevaSetu Backend API on App Runner - ${environment} environment`,
  ecrRepositoryUri: `${accountId}.dkr.ecr.${region}.amazonaws.com/sevasetu-backend-${environment}`,
  opensearchEndpoint: process.env.OPENSEARCH_ENDPOINT || '',
  corsAllowedOrigins: process.env.CORS_ALLOWED_ORIGINS,
});
// Ensure ECR repo exists before App Runner tries to pull the image
appRunnerStack.addDependency(ecrStack);

// Step 3: Deploy frontend hosting (S3 + CloudFront)
new FrontendStack(app, `SevasetuFrontendStack-${environment}`, {
  environment: environment as 'dev' | 'staging' | 'prod',
  env,
  description: `SevaSetu React Dashboard on S3+CloudFront - ${environment} environment`,
});

app.synth();
