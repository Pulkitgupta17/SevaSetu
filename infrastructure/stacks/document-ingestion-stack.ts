import * as cdk from 'aws-cdk-lib';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as lambdaNodejs from 'aws-cdk-lib/aws-lambda-nodejs';
import * as s3n from 'aws-cdk-lib/aws-s3-notifications';
import * as events from 'aws-cdk-lib/aws-events';
import * as iam from 'aws-cdk-lib/aws-iam';
import { Construct } from 'constructs';
import * as path from 'path';

export interface DocumentIngestionStackProps extends cdk.StackProps {
  environment: 'dev' | 'staging' | 'prod';
}

/**
 * CDK Stack for Document Ingestion Service
 * 
 * This stack creates:
 * - S3 bucket with KMS encryption for secure document storage
 * - Lambda function for document validation and metadata extraction
 * - EventBridge event bus for processing pipeline integration
 * - IAM roles and policies for secure access
 * 
 * Requirements: 1.1, 7.1, 7.2
 */
export class DocumentIngestionStack extends cdk.Stack {
  public readonly documentBucket: s3.Bucket;
  public readonly eventBus: events.EventBus;
  public readonly uploadHandler: lambda.Function;

  constructor(scope: Construct, id: string, props: DocumentIngestionStackProps) {
    super(scope, id, props);

    // Create KMS key for S3 encryption
    const encryptionKey = new kms.Key(this, 'DocumentEncryptionKey', {
      description: 'KMS key for SevaSetu medical document encryption',
      enableKeyRotation: true,
      removalPolicy: props.environment === 'prod' 
        ? cdk.RemovalPolicy.RETAIN 
        : cdk.RemovalPolicy.DESTROY,
      alias: `sevasetu-documents-${props.environment}`
    });

    // Create S3 bucket with server-side encryption
    this.documentBucket = new s3.Bucket(this, 'DocumentBucket', {
      bucketName: `sevasetu-documents-${props.environment}-${this.account}`,
      encryption: s3.BucketEncryption.KMS,
      encryptionKey: encryptionKey,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      versioned: true,
      lifecycleRules: [
        {
          id: 'archive-old-documents',
          enabled: true,
          transitions: [
            {
              storageClass: s3.StorageClass.INTELLIGENT_TIERING,
              transitionAfter: cdk.Duration.days(90)
            }
          ]
        }
      ],
      serverAccessLogsPrefix: 'access-logs/',
      enforceSSL: true,
      removalPolicy: props.environment === 'prod'
        ? cdk.RemovalPolicy.RETAIN
        : cdk.RemovalPolicy.DESTROY,
      autoDeleteObjects: props.environment !== 'prod'
    });

    // Create EventBridge event bus for processing pipeline
    this.eventBus = new events.EventBus(this, 'ProcessingEventBus', {
      eventBusName: `sevasetu-event-bus-${props.environment}`
    });

    // Create Lambda function for document upload handling
    this.uploadHandler = new lambdaNodejs.NodejsFunction(this, 'DocumentUploadHandler', {
      functionName: `sevasetu-document-upload-${props.environment}`,
      entry: path.join(__dirname, '../../src/lambda/document-upload-handler.ts'),
      handler: 'handler',
      runtime: lambda.Runtime.NODEJS_20_X,
      architecture: lambda.Architecture.ARM_64,
      timeout: cdk.Duration.seconds(30),
      memorySize: 512,
      environment: {
        EVENT_BUS_NAME: this.eventBus.eventBusName,
        ENVIRONMENT: props.environment
      },
      bundling: {
        minify: true,
        sourceMap: true,
        target: 'es2020',
        externalModules: ['@aws-sdk/*']
      },
      tracing: lambda.Tracing.ACTIVE
    });

    // Grant Lambda permissions to read from S3
    this.documentBucket.grantRead(this.uploadHandler);
    
    // Grant Lambda permissions to use KMS key
    encryptionKey.grantDecrypt(this.uploadHandler);

    // Grant Lambda permissions to publish to EventBridge
    this.eventBus.grantPutEventsTo(this.uploadHandler);

    // Add S3 event notification to trigger Lambda on object creation
    this.documentBucket.addEventNotification(
      s3.EventType.OBJECT_CREATED,
      new s3n.LambdaDestination(this.uploadHandler),
      {
        prefix: 'uploads/'
      }
    );

    // Add CloudWatch Logs permissions
    this.uploadHandler.addToRolePolicy(new iam.PolicyStatement({
      effect: iam.Effect.ALLOW,
      actions: [
        'logs:CreateLogGroup',
        'logs:CreateLogStream',
        'logs:PutLogEvents'
      ],
      resources: [`arn:aws:logs:${this.region}:${this.account}:log-group:/aws/lambda/*`]
    }));

    // Outputs
    new cdk.CfnOutput(this, 'DocumentBucketName', {
      value: this.documentBucket.bucketName,
      description: 'S3 bucket for medical document storage',
      exportName: `sevasetu-document-bucket-${props.environment}`
    });

    new cdk.CfnOutput(this, 'DocumentBucketArn', {
      value: this.documentBucket.bucketArn,
      description: 'ARN of the document bucket',
      exportName: `sevasetu-document-bucket-arn-${props.environment}`
    });

    new cdk.CfnOutput(this, 'EventBusName', {
      value: this.eventBus.eventBusName,
      description: 'EventBridge event bus for processing pipeline',
      exportName: `sevasetu-event-bus-${props.environment}`
    });

    new cdk.CfnOutput(this, 'EventBusArn', {
      value: this.eventBus.eventBusArn,
      description: 'ARN of the EventBridge event bus',
      exportName: `sevasetu-event-bus-arn-${props.environment}`
    });

    new cdk.CfnOutput(this, 'UploadHandlerArn', {
      value: this.uploadHandler.functionArn,
      description: 'ARN of the document upload handler Lambda',
      exportName: `sevasetu-upload-handler-arn-${props.environment}`
    });

    new cdk.CfnOutput(this, 'EncryptionKeyId', {
      value: encryptionKey.keyId,
      description: 'KMS key ID for document encryption',
      exportName: `sevasetu-encryption-key-${props.environment}`
    });

    // Tags for resource management
    cdk.Tags.of(this).add('Project', 'SevaSetu');
    cdk.Tags.of(this).add('Component', 'DocumentIngestion');
    cdk.Tags.of(this).add('Environment', props.environment);
    cdk.Tags.of(this).add('ManagedBy', 'CDK');
  }
}
