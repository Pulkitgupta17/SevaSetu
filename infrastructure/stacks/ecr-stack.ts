import * as cdk from 'aws-cdk-lib';
import * as ecr from 'aws-cdk-lib/aws-ecr';
import { Construct } from 'constructs';

export interface ECRStackProps extends cdk.StackProps {
  environment: 'dev' | 'staging' | 'prod';
}

/**
 * Lightweight stack that creates the ECR repository for the backend Docker image.
 * Deployed BEFORE the App Runner stack so the image can be pushed first.
 */
export class ECRStack extends cdk.Stack {
  public readonly repository: ecr.Repository;

  constructor(scope: Construct, id: string, props: ECRStackProps) {
    super(scope, id, props);

    const { environment } = props;

    this.repository = new ecr.Repository(this, 'BackendRepo', {
      repositoryName: `sevasetu-backend-${environment}`,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
      imageTagMutability: ecr.TagMutability.MUTABLE,
      lifecycleRules: [
        {
          maxImageCount: 5,
          description: 'Keep only the last 5 images',
        },
      ],
    });

    new cdk.CfnOutput(this, 'RepositoryUri', {
      value: this.repository.repositoryUri,
      description: 'ECR Repository URI — use this to tag and push your Docker image',
      exportName: `sevasetu-ecr-uri-${environment}`,
    });

    new cdk.CfnOutput(this, 'RepositoryName', {
      value: this.repository.repositoryName,
      exportName: `sevasetu-ecr-name-${environment}`,
    });
  }
}
