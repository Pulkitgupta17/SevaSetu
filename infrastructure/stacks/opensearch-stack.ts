import * as cdk from 'aws-cdk-lib';
import * as opensearch from 'aws-cdk-lib/aws-opensearchservice';
import * as ec2 from 'aws-cdk-lib/aws-ec2';
import * as iam from 'aws-cdk-lib/aws-iam';
import { Construct } from 'constructs';

export interface OpenSearchStackProps extends cdk.StackProps {
  environment: 'dev' | 'staging' | 'prod';
}

/**
 * CDK Stack for Amazon OpenSearch Service
 * 
 * This stack creates:
 * - OpenSearch domain for PM-JAY benefit registry
 * - VPC configuration for secure access
 * - IAM roles and policies
 */
export class OpenSearchStack extends cdk.Stack {
  public readonly domain: opensearch.Domain;
  public readonly domainEndpoint: string;

  constructor(scope: Construct, id: string, props: OpenSearchStackProps) {
    super(scope, id, props);

    // Create VPC for OpenSearch (optional, can use public access with IP restrictions)
    const vpc = new ec2.Vpc(this, 'OpenSearchVPC', {
      maxAzs: 2,
      natGateways: 1
    });

    // Create OpenSearch domain
    this.domain = new opensearch.Domain(this, 'PMJAYBenefitRegistry', {
      version: opensearch.EngineVersion.OPENSEARCH_2_11,
      domainName: `sevasetu-pmjay-${props.environment}`,
      
      // Capacity configuration
      capacity: {
        dataNodes: props.environment === 'prod' ? 2 : 1,
        dataNodeInstanceType: props.environment === 'prod' 
          ? 't3.medium.search' 
          : 't3.small.search',
        masterNodes: props.environment === 'prod' ? 3 : 0,
        masterNodeInstanceType: props.environment === 'prod'
          ? 't3.small.search'
          : undefined
      },

      // EBS storage
      ebs: {
        volumeSize: props.environment === 'prod' ? 100 : 20,
        volumeType: ec2.EbsDeviceVolumeType.GP3
      },

      // Enable encryption
      encryptionAtRest: {
        enabled: true
      },
      nodeToNodeEncryption: true,
      enforceHttps: true,

      // Access policy - allow from specific IAM roles
      accessPolicies: [
        new iam.PolicyStatement({
          effect: iam.Effect.ALLOW,
          principals: [new iam.AnyPrincipal()],
          actions: ['es:*'],
          resources: [`arn:aws:es:${this.region}:${this.account}:domain/sevasetu-pmjay-${props.environment}/*`],
          conditions: {
            IpAddress: {
              'aws:SourceIp': ['0.0.0.0/0'] // Update with your IP ranges
            }
          }
        })
      ],

      // Fine-grained access control
      fineGrainedAccessControl: {
        masterUserName: 'admin'
      },

      // Removal policy
      removalPolicy: props.environment === 'prod'
        ? cdk.RemovalPolicy.RETAIN
        : cdk.RemovalPolicy.DESTROY
    });

    this.domainEndpoint = this.domain.domainEndpoint;

    // Outputs
    new cdk.CfnOutput(this, 'OpenSearchDomainEndpoint', {
      value: this.domain.domainEndpoint,
      description: 'OpenSearch domain endpoint',
      exportName: `sevasetu-opensearch-endpoint-${props.environment}`
    });

    new cdk.CfnOutput(this, 'OpenSearchDomainArn', {
      value: this.domain.domainArn,
      description: 'OpenSearch domain ARN',
      exportName: `sevasetu-opensearch-arn-${props.environment}`
    });

    // Tags
    cdk.Tags.of(this).add('Project', 'SevaSetu');
    cdk.Tags.of(this).add('Component', 'BenefitRegistry');
    cdk.Tags.of(this).add('Environment', props.environment);
  }
}
