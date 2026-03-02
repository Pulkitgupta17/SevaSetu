# AWS Integration Checklist

Use this checklist to track your AWS integration progress.

## Phase 1: Prerequisites ✅

- [ ] AWS Account created
- [ ] AWS CLI installed
- [ ] AWS credentials configured (`aws configure`)
- [ ] Node.js 18+ installed
- [ ] Python 3.9+ installed
- [ ] AWS CDK installed (`npm install -g aws-cdk`)
- [ ] Git repository cloned

## Phase 2: AWS Service Access 🔐

- [ ] Bedrock access requested
  - [ ] Claude 3 Sonnet model enabled
  - [ ] Titan Embeddings model enabled
  - [ ] Model access approved (check status)
- [ ] Textract service available in region
- [ ] Comprehend Medical service available in region
- [ ] Polly service available in region
- [ ] OpenSearch service available in region

## Phase 3: Infrastructure Deployment 🏗️

- [ ] CDK bootstrapped (`cdk bootstrap`)
- [ ] Document Ingestion Stack deployed
  - [ ] S3 bucket created
  - [ ] Lambda function deployed
  - [ ] EventBridge event bus created
  - [ ] KMS key created
  - [ ] Stack outputs verified
- [ ] OpenSearch Stack deployed (15-20 min wait)
  - [ ] OpenSearch domain created
  - [ ] Domain endpoint obtained
  - [ ] Domain status: Active
  - [ ] Index created

## Phase 4: Environment Configuration ⚙️

### lipi-scan-server
- [ ] `.env` file updated
- [ ] `MOCK_MODE=false` set
- [ ] AWS credentials configured
- [ ] `AWS_REGION` set correctly
- [ ] Textract configuration added

### sanskriti-liaison-server
- [ ] `.env` file updated
- [ ] `MOCK_MODE=false` set
- [ ] AWS credentials configured
- [ ] `BEDROCK_MODEL_ID` configured
- [ ] Polly voice IDs configured

### sarthi-registry-server
- [ ] `.env` file updated
- [ ] `MOCK_MODE=false` set
- [ ] AWS credentials configured
- [ ] `OPENSEARCH_ENDPOINT` configured
- [ ] `OPENSEARCH_INDEX` configured

## Phase 5: Data Loading 📊

- [ ] PM-JAY benefit data prepared
- [ ] OpenSearch index created
- [ ] Sample data loaded successfully
- [ ] Data verification completed
- [ ] Test search performed

## Phase 6: Service Testing 🧪

### Textract Service
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Can extract text from sample document
- [ ] Confidence scores returned
- [ ] Multi-page documents work

### Comprehend Medical Service
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Medications extracted correctly
- [ ] Diagnoses identified
- [ ] ICD-10 codes mapped
- [ ] SNOMED codes mapped
- [ ] Indian terminology recognized

### Bedrock Translation Service
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Hindi translation works
- [ ] Tamil translation works
- [ ] Marathi translation works
- [ ] Cultural analogies generated
- [ ] Confidence scores returned

### Polly Voice Service
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Hindi voice synthesis works
- [ ] Audio quality acceptable
- [ ] SSML formatting works

### OpenSearch Service
- [ ] Connection successful
- [ ] Index exists
- [ ] Search by ICD-10 works
- [ ] Search by SNOMED works
- [ ] Semantic search works
- [ ] Similar procedures found

## Phase 7: Integration Testing 🔗

- [ ] MCP servers start successfully
- [ ] Dashboard starts successfully
- [ ] Document upload works
- [ ] OCR extraction works
- [ ] Clinical entities extracted
- [ ] Benefits matched correctly
- [ ] Translation works
- [ ] Voice synthesis works
- [ ] End-to-end flow complete

## Phase 8: Monitoring Setup 📈

- [ ] CloudWatch dashboard created
- [ ] Alarms configured
  - [ ] High error rate alarm
  - [ ] Slow response time alarm
  - [ ] Cost anomaly alarm
  - [ ] Service quota alarm
- [ ] Log groups configured
- [ ] Log retention set (7 days for dev)
- [ ] Metrics collection enabled

## Phase 9: Security Hardening 🔒

- [ ] IAM roles reviewed
- [ ] Least privilege policies applied
- [ ] S3 bucket policies configured
- [ ] OpenSearch access policies set
- [ ] Encryption at rest enabled
- [ ] Encryption in transit enabled
- [ ] CloudTrail enabled
- [ ] GuardDuty enabled (optional)
- [ ] Secrets Manager configured (optional)

## Phase 10: Cost Optimization 💰

- [ ] Billing alerts configured
- [ ] Cost allocation tags added
- [ ] S3 lifecycle policies set
- [ ] CloudWatch log retention optimized
- [ ] Reserved instances considered (production)
- [ ] Cost Explorer reviewed
- [ ] Budget created

## Phase 11: Documentation 📝

- [ ] Architecture diagram updated
- [ ] API documentation updated
- [ ] Deployment guide reviewed
- [ ] Troubleshooting guide reviewed
- [ ] Runbook created
- [ ] Team trained

## Phase 12: Production Readiness 🚀

- [ ] Load testing completed
- [ ] Performance benchmarks met
- [ ] Disaster recovery plan created
- [ ] Backup procedures documented
- [ ] Rollback plan tested
- [ ] On-call rotation established
- [ ] Incident response plan created

## Verification Commands

```bash
# Check AWS credentials
aws sts get-caller-identity

# Check stack status
aws cloudformation describe-stacks --stack-name SevasetuOpenSearchStack-dev

# Check OpenSearch domain
aws opensearch describe-domain --domain-name sevasetu-pmjay-dev

# Check Bedrock models
aws bedrock list-foundation-models --region us-east-1

# Test Textract
aws textract detect-document-text --document '{"Bytes":"..."}'

# View logs
aws logs tail /aws/lambda/sevasetu-document-upload-dev --follow
```

## Rollback Checklist

If you need to rollback:

- [ ] Set `MOCK_MODE=true` in all `.env` files
- [ ] Restart MCP servers
- [ ] Verify mock mode working
- [ ] Document issues encountered
- [ ] Plan fixes

## Cleanup Checklist

To remove all AWS resources:

- [ ] Backup any important data
- [ ] Export OpenSearch data if needed
- [ ] Run `cdk destroy --all`
- [ ] Verify S3 buckets deleted
- [ ] Verify OpenSearch domain deleted
- [ ] Check for orphaned resources
- [ ] Verify no ongoing charges

## Notes

Use this section to track issues, decisions, and important information:

```
Date: ___________
Issue: ___________
Resolution: ___________

Date: ___________
Decision: ___________
Rationale: ___________
```

## Sign-off

- [ ] Development environment tested and approved
- [ ] Staging environment tested and approved (if applicable)
- [ ] Production deployment approved
- [ ] Team trained and ready
- [ ] Documentation complete
- [ ] Monitoring active

**Approved by**: ___________  
**Date**: ___________  
**Signature**: ___________
