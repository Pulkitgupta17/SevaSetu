"""
One-time setup script to create required AWS resources for SevaSetu backend.
Run this before starting the backend for the first time.

Usage: python backend/setup_resources.py
"""

import os
import sys
import boto3
from botocore.exceptions import ClientError

# Load env vars from .env file if present
from pathlib import Path

def load_env():
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, value = line.partition("=")
                    os.environ.setdefault(key.strip(), value.strip())

load_env()

REGION = os.getenv("AWS_REGION", "us-east-1")
PATIENTS_TABLE = os.getenv("DYNAMODB_PATIENTS_TABLE", "sevasetu-patients")
CASES_TABLE = os.getenv("DYNAMODB_CASES_TABLE", "sevasetu-cases")
DOCUMENTS_TABLE = os.getenv("DYNAMODB_DOCUMENTS_TABLE", "sevasetu-documents")
AUDIO_BUCKET = os.getenv("S3_AUDIO_BUCKET", "sevasetu-audio-dev")

dynamodb = boto3.client("dynamodb", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)


def create_table_if_not_exists(table_name: str, key_schema: list, attribute_definitions: list, gsi: list = None):
    try:
        dynamodb.describe_table(TableName=table_name)
        print(f"  ✅ Table '{table_name}' already exists — skipping")
        return
    except ClientError as e:
        if e.response["Error"]["Code"] != "ResourceNotFoundException":
            raise

    kwargs = {
        "TableName": table_name,
        "KeySchema": key_schema,
        "AttributeDefinitions": attribute_definitions,
        "BillingMode": "PAY_PER_REQUEST",
    }
    if gsi:
        kwargs["GlobalSecondaryIndexes"] = gsi

    dynamodb.create_table(**kwargs)

    # Wait for table to be active
    waiter = dynamodb.get_waiter("table_exists")
    waiter.wait(TableName=table_name)
    print(f"  ✅ Table '{table_name}' created")


def create_s3_bucket_if_not_exists(bucket_name: str):
    try:
        s3.head_bucket(Bucket=bucket_name)
        print(f"  ✅ S3 bucket '{bucket_name}' already exists — skipping")
        return
    except ClientError as e:
        error_code = int(e.response["Error"]["Code"])
        if error_code != 404:
            raise

    if REGION == "us-east-1":
        s3.create_bucket(Bucket=bucket_name)
    else:
        s3.create_bucket(
            Bucket=bucket_name,
            CreateBucketConfiguration={"LocationConstraint": REGION},
        )

    # Block public access
    s3.put_public_access_block(
        Bucket=bucket_name,
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": True,
            "IgnorePublicAcls": True,
            "BlockPublicPolicy": True,
            "RestrictPublicBuckets": True,
        },
    )
    print(f"  ✅ S3 bucket '{bucket_name}' created")


def main():
    print("\n🔧 SevaSetu — Setting up AWS resources")
    print(f"   Region: {REGION}\n")

    print("📦 DynamoDB Tables:")
    # Patients table
    create_table_if_not_exists(
        PATIENTS_TABLE,
        key_schema=[{"AttributeName": "patientId", "KeyType": "HASH"}],
        attribute_definitions=[{"AttributeName": "patientId", "AttributeType": "S"}],
    )

    # Cases table
    create_table_if_not_exists(
        CASES_TABLE,
        key_schema=[{"AttributeName": "patientId", "KeyType": "HASH"}],
        attribute_definitions=[{"AttributeName": "patientId", "AttributeType": "S"}],
    )

    # Documents table with GSI on patientId
    create_table_if_not_exists(
        DOCUMENTS_TABLE,
        key_schema=[{"AttributeName": "documentId", "KeyType": "HASH"}],
        attribute_definitions=[
            {"AttributeName": "documentId", "AttributeType": "S"},
            {"AttributeName": "patientId", "AttributeType": "S"},
        ],
        gsi=[
            {
                "IndexName": "patientId-index",
                "KeySchema": [{"AttributeName": "patientId", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
    )

    print("\n🪣 S3 Buckets:")
    create_s3_bucket_if_not_exists(AUDIO_BUCKET)

    print("\n✅ All resources ready!\n")


if __name__ == "__main__":
    main()
