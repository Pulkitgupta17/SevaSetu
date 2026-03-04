import * as cdk from 'aws-cdk-lib';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as s3 from 'aws-cdk-lib/aws-s3';
import { Construct } from 'constructs';

export interface DynamoDBStackProps extends cdk.StackProps {
  environment: 'dev' | 'staging' | 'prod';
}

/**
 * CDK Stack for SevaSetu DynamoDB tables and audio S3 bucket.
 *
 * Creates:
 *   - sevasetu-patients — patient registry
 *   - sevasetu-cases    — processing case per patient
 *   - sevasetu-documents — processed medical documents (GSI on patientId)
 *   - sevasetu-audio-{env} S3 bucket — Polly audio output
 */
export class DynamoDBStack extends cdk.Stack {
  public readonly patientsTable: dynamodb.Table;
  public readonly casesTable: dynamodb.Table;
  public readonly documentsTable: dynamodb.Table;
  public readonly audioBucket: s3.Bucket;

  constructor(scope: Construct, id: string, props: DynamoDBStackProps) {
    super(scope, id, props);

    const removalPolicy =
      props.environment === 'prod'
        ? cdk.RemovalPolicy.RETAIN
        : cdk.RemovalPolicy.DESTROY;

    // ── Patients table ──────────────────────────────────────────────────
    this.patientsTable = new dynamodb.Table(this, 'PatientsTable', {
      tableName: `sevasetu-patients`,
      partitionKey: { name: 'patientId', type: dynamodb.AttributeType.STRING },
      billingMode: dynamodb.BillingMode.PAY_PER_REQUEST,
      removalPolicy,
      pointInTimeRecovery: props.environment === 'prod',
    });

    // ── Cases table ─────────────────────────────────────────────────────
    this.casesTable = new dynamodb.Table(this, 'CasesTable', {
      tableName: `sevasetu-cases`,
      partitionKey: { name: 'patientId', type: dynamodb.AttributeType.STRING },
      billingMode: dynamodb.BillingMode.PAY_PER_REQUEST,
      removalPolicy,
      pointInTimeRecovery: props.environment === 'prod',
    });

    // ── Documents table (with patientId GSI) ────────────────────────────
    this.documentsTable = new dynamodb.Table(this, 'DocumentsTable', {
      tableName: `sevasetu-documents`,
      partitionKey: { name: 'documentId', type: dynamodb.AttributeType.STRING },
      billingMode: dynamodb.BillingMode.PAY_PER_REQUEST,
      removalPolicy,
      pointInTimeRecovery: props.environment === 'prod',
    });

    this.documentsTable.addGlobalSecondaryIndex({
      indexName: 'patientId-index',
      partitionKey: { name: 'patientId', type: dynamodb.AttributeType.STRING },
      projectionType: dynamodb.ProjectionType.ALL,
    });

    // ── Audio S3 bucket ─────────────────────────────────────────────────
    this.audioBucket = new s3.Bucket(this, 'AudioBucket', {
      bucketName: `sevasetu-audio-${props.environment}`,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      lifecycleRules: [
        {
          id: 'expire-audio',
          enabled: true,
          expiration: cdk.Duration.days(7), // Audio files expire after 7 days
        },
      ],
      enforceSSL: true,
      removalPolicy,
      autoDeleteObjects: props.environment !== 'prod',
    });

    // ── CloudFormation Outputs ───────────────────────────────────────────
    new cdk.CfnOutput(this, 'PatientsTableName', {
      value: this.patientsTable.tableName,
      exportName: `sevasetu-patients-table-${props.environment}`,
    });

    new cdk.CfnOutput(this, 'CasesTableName', {
      value: this.casesTable.tableName,
      exportName: `sevasetu-cases-table-${props.environment}`,
    });

    new cdk.CfnOutput(this, 'DocumentsTableName', {
      value: this.documentsTable.tableName,
      exportName: `sevasetu-documents-table-${props.environment}`,
    });

    new cdk.CfnOutput(this, 'AudioBucketName', {
      value: this.audioBucket.bucketName,
      exportName: `sevasetu-audio-bucket-${props.environment}`,
    });

    cdk.Tags.of(this).add('Project', 'SevaSetu');
    cdk.Tags.of(this).add('Component', 'DataStorage');
    cdk.Tags.of(this).add('Environment', props.environment);
    cdk.Tags.of(this).add('ManagedBy', 'CDK');
  }
}
