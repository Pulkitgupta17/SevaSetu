import * as cdk from 'aws-cdk-lib';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as cloudfront from 'aws-cdk-lib/aws-cloudfront';
import * as origins from 'aws-cdk-lib/aws-cloudfront-origins';
import * as iam from 'aws-cdk-lib/aws-iam';
import { Construct } from 'constructs';

export interface FrontendStackProps extends cdk.StackProps {
  environment: 'dev' | 'staging' | 'prod';
}

/**
 * Hosts the SevaSetu React dashboard as a static website via S3 + CloudFront.
 *
 * After deploying:
 *   1. Build the dashboard: cd dashboard && VITE_API_BASE_URL=<AppRunnerUrl> npm run build
 *   2. Upload: aws s3 sync dashboard/dist s3://<FrontendBucketName> --delete
 *   3. Invalidate cache: aws cloudfront create-invalidation --distribution-id <DistributionId> --paths "/*"
 */
export class FrontendStack extends cdk.Stack {
  public readonly bucketName: string;
  public readonly distributionId: string;
  public readonly distributionUrl: string;

  constructor(scope: Construct, id: string, props: FrontendStackProps) {
    super(scope, id, props);

    const { environment } = props;

    // Private S3 bucket — access only via CloudFront
    const bucket = new s3.Bucket(this, 'FrontendBucket', {
      bucketName: `sevasetu-dashboard-${environment}-${this.account}`,
      removalPolicy:
        environment === 'prod' ? cdk.RemovalPolicy.RETAIN : cdk.RemovalPolicy.DESTROY,
      autoDeleteObjects: environment !== 'prod',
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      encryption: s3.BucketEncryption.S3_MANAGED,
      versioned: false,
    });

    this.bucketName = bucket.bucketName;

    // CloudFront Origin Access Control (OAC) — modern replacement for OAI
    const oac = new cloudfront.CfnOriginAccessControl(this, 'OAC', {
      originAccessControlConfig: {
        name: `sevasetu-dashboard-oac-${environment}`,
        originAccessControlOriginType: 's3',
        signingBehavior: 'always',
        signingProtocol: 'sigv4',
      },
    });

    // Cache policy — aggressive caching for hashed assets, no cache for index.html
    const distribution = new cloudfront.Distribution(this, 'Distribution', {
      comment: `SevaSetu Dashboard — ${environment}`,
      defaultBehavior: {
        origin: new origins.S3Origin(bucket),
        viewerProtocolPolicy: cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
        cachePolicy: cloudfront.CachePolicy.CACHING_OPTIMIZED,
        allowedMethods: cloudfront.AllowedMethods.ALLOW_GET_HEAD,
        compress: true,
      },
      defaultRootObject: 'index.html',
      // SPA: return index.html for all 403/404 so React Router handles navigation
      errorResponses: [
        {
          httpStatus: 403,
          responseHttpStatus: 200,
          responsePagePath: '/index.html',
          ttl: cdk.Duration.seconds(0),
        },
        {
          httpStatus: 404,
          responseHttpStatus: 200,
          responsePagePath: '/index.html',
          ttl: cdk.Duration.seconds(0),
        },
      ],
      priceClass: cloudfront.PriceClass.PRICE_CLASS_200, // Asia + US + EU
    });

    this.distributionId = distribution.distributionId;
    this.distributionUrl = `https://${distribution.distributionDomainName}`;

    // Attach OAC to the S3 origin and remove the default OAI
    const cfnDistribution = distribution.node.defaultChild as cloudfront.CfnDistribution;
    cfnDistribution.addPropertyOverride('DistributionConfig.Origins.0.OriginAccessControlId', oac.attrId);
    cfnDistribution.addPropertyOverride('DistributionConfig.Origins.0.S3OriginConfig.OriginAccessIdentity', '');

    // Bucket policy: allow CloudFront OAC to read objects
    bucket.addToResourcePolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        principals: [new iam.ServicePrincipal('cloudfront.amazonaws.com')],
        actions: ['s3:GetObject'],
        resources: [`${bucket.bucketArn}/*`],
        conditions: {
          StringEquals: {
            'AWS:SourceArn': `arn:aws:cloudfront::${this.account}:distribution/${distribution.distributionId}`,
          },
        },
      })
    );

    new cdk.CfnOutput(this, 'CloudFrontUrl', {
      value: this.distributionUrl,
      description: '✅ SHARE THIS URL — SevaSetu dashboard public URL',
      exportName: `sevasetu-frontend-url-${environment}`,
    });

    new cdk.CfnOutput(this, 'FrontendBucketName', {
      value: bucket.bucketName,
      description: 'Upload dashboard/dist here: aws s3 sync dashboard/dist s3://<this-value> --delete',
      exportName: `sevasetu-frontend-bucket-${environment}`,
    });

    new cdk.CfnOutput(this, 'DistributionId', {
      value: distribution.distributionId,
      description: 'CloudFront Distribution ID for cache invalidation after frontend updates',
      exportName: `sevasetu-cloudfront-id-${environment}`,
    });
  }
}
