import * as cdk from 'aws-cdk-lib';
import * as apprunner from 'aws-cdk-lib/aws-apprunner';
import * as iam from 'aws-cdk-lib/aws-iam';
import { Construct } from 'constructs';

export interface AppRunnerStackProps extends cdk.StackProps {
  environment: 'dev' | 'staging' | 'prod';
  /** ECR repository URI from the ECRStack output, e.g. 1234.dkr.ecr.us-east-1.amazonaws.com/sevasetu-backend-dev */
  ecrRepositoryUri: string;
  // AWS resource names (already created by setup_resources.py)
  opensearchEndpoint?: string;
  /** Comma-separated list of allowed CORS origins (e.g. your CloudFront URL). Defaults to localhost only. */
  corsAllowedOrigins?: string;
}

/**
 * Deploys the SevaSetu FastAPI backend as an AWS App Runner service.
 *
 * - Uses IAM instance role for AWS service calls (no hardcoded credentials)
 * - Reads config from environment variables set here (overrides any .env file)
 * - Auto-deploys new images pushed to ECR
 */
export class AppRunnerStack extends cdk.Stack {
  public readonly serviceUrl: cdk.CfnOutput;

  constructor(scope: Construct, id: string, props: AppRunnerStackProps) {
    super(scope, id, props);

    const { environment, ecrRepositoryUri } = props;

    // IAM role that App Runner uses to pull images from ECR
    const accessRole = new iam.Role(this, 'AppRunnerECRAccessRole', {
      roleName: `sevasetu-apprunner-ecr-${environment}`,
      assumedBy: new iam.ServicePrincipal('build.apprunner.amazonaws.com'),
      managedPolicies: [
        iam.ManagedPolicy.fromAwsManagedPolicyName(
          'service-role/AWSAppRunnerServicePolicyForECRAccess'
        ),
      ],
    });

    // IAM role that the App Runner container assumes at runtime
    const instanceRole = new iam.Role(this, 'AppRunnerInstanceRole', {
      roleName: `sevasetu-apprunner-instance-${environment}`,
      assumedBy: new iam.ServicePrincipal('tasks.apprunner.amazonaws.com'),
    });

    instanceRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: [
          'dynamodb:PutItem',
          'dynamodb:GetItem',
          'dynamodb:UpdateItem',
          'dynamodb:DeleteItem',
          'dynamodb:Query',
          'dynamodb:Scan',
          'dynamodb:BatchWriteItem',
          'dynamodb:BatchGetItem',
        ],
        resources: [`arn:aws:dynamodb:*:${this.account}:table/sevasetu-*`],
      })
    );

    instanceRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: ['s3:PutObject', 's3:GetObject', 's3:DeleteObject', 's3:ListBucket'],
        resources: ['arn:aws:s3:::sevasetu-*', 'arn:aws:s3:::sevasetu-*/*'],
      })
    );

    instanceRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: [
          'textract:DetectDocumentText',
          'textract:AnalyzeDocument',
          'textract:StartDocumentTextDetection',
          'textract:GetDocumentTextDetection',
        ],
        resources: ['*'],
      })
    );

    instanceRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: [
          'comprehendmedical:DetectEntitiesV2',
          'comprehendmedical:InferMedicationNER',
          'comprehendmedical:InferICD10CM',
        ],
        resources: ['*'],
      })
    );

    instanceRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: ['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream'],
        resources: ['*'],
      })
    );

    instanceRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: ['polly:SynthesizeSpeech', 'polly:DescribeVoices'],
        resources: ['*'],
      })
    );

    // OpenSearch (used if MOCK_MODE=false)
    instanceRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: ['es:ESHttpGet', 'es:ESHttpPost', 'es:ESHttpPut', 'es:ESHttpDelete'],
        resources: ['*'],
      })
    );

    const envVars: apprunner.CfnService.KeyValuePairProperty[] = [
      { name: 'AWS_REGION', value: this.region },
      { name: 'MOCK_MODE', value: 'false' },
      { name: 'DYNAMODB_PATIENTS_TABLE', value: 'sevasetu-patients' },
      { name: 'DYNAMODB_CASES_TABLE', value: 'sevasetu-cases' },
      { name: 'DYNAMODB_DOCUMENTS_TABLE', value: 'sevasetu-documents' },
      { name: 'DYNAMODB_BENEFITS_TABLE', value: 'sevasetu-benefits' },
      { name: 'S3_DOCUMENTS_BUCKET', value: `sevasetu-documents-${environment}-${cdk.Aws.ACCOUNT_ID}` },
      { name: 'S3_AUDIO_BUCKET', value: 'sevasetu-audio-dev' },
      { name: 'BEDROCK_MODEL_ID', value: 'anthropic.claude-3-haiku-20240307-v1:0' },
      { name: 'CORS_ALLOWED_ORIGINS', value: props.corsAllowedOrigins || 'http://localhost:3000,http://localhost:5173' },
    ];

    if (props.opensearchEndpoint) {
      envVars.push({ name: 'OPENSEARCH_ENDPOINT', value: props.opensearchEndpoint });
    }

    const service = new apprunner.CfnService(this, 'BackendService', {
      serviceName: `sevasetu-backend-${environment}`,
      sourceConfiguration: {
        authenticationConfiguration: {
          accessRoleArn: accessRole.roleArn,
        },
        autoDeploymentsEnabled: true,
        imageRepository: {
          imageIdentifier: `${ecrRepositoryUri}:latest`,
          imageRepositoryType: 'ECR',
          imageConfiguration: {
            port: '8000',
            runtimeEnvironmentVariables: envVars,
          },
        },
      },
      instanceConfiguration: {
        instanceRoleArn: instanceRole.roleArn,
        cpu: '1 vCPU',
        memory: '2 GB',
      },
      healthCheckConfiguration: {
        protocol: 'HTTP',
        path: '/health',
        interval: 10,
        timeout: 5,
        healthyThreshold: 1,
        unhealthyThreshold: 5,
      },
    });

    // Roles are referenced by ARN, so CloudFormation automatically orders them first.
    // No manual addDependency needed.

    this.serviceUrl = new cdk.CfnOutput(this, 'ServiceUrl', {
      value: `https://${service.attrServiceUrl}`,
      description: 'App Runner backend URL — use as VITE_API_BASE_URL when building the frontend',
      exportName: `sevasetu-backend-url-${environment}`,
    });

    new cdk.CfnOutput(this, 'ServiceArn', {
      value: service.attrServiceArn,
      exportName: `sevasetu-backend-arn-${environment}`,
    });
  }
}
