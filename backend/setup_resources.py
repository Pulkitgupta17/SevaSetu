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
ACCOUNT_ID = os.getenv("AWS_ACCOUNT_ID", "")
PATIENTS_TABLE = os.getenv("DYNAMODB_PATIENTS_TABLE", "sevasetu-patients")
CASES_TABLE = os.getenv("DYNAMODB_CASES_TABLE", "sevasetu-cases")
DOCUMENTS_TABLE = os.getenv("DYNAMODB_DOCUMENTS_TABLE", "sevasetu-documents")
BENEFITS_TABLE = os.getenv("DYNAMODB_BENEFITS_TABLE", "sevasetu-benefits")
AUDIO_BUCKET = os.getenv("S3_AUDIO_BUCKET", "sevasetu-audio-dev")

dynamodb = boto3.client("dynamodb", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)


def create_table_if_not_exists(table_name: str, key_schema: list, attribute_definitions: list, gsi: list = None) -> bool:
    """Create DynamoDB table if it doesn't exist. Returns True if newly created."""
    try:
        dynamodb.describe_table(TableName=table_name)
        print(f"  ✅ Table '{table_name}' already exists — skipping")
        return False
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
    return True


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


def _seed_benefits_if_empty():
    """Populate sevasetu-benefits with real PM-JAY data if the table is empty."""
    dynamodb_res = boto3.resource("dynamodb", region_name=REGION)
    table = dynamodb_res.Table(BENEFITS_TABLE)

    # Check if table already has data
    response = table.scan(Limit=1, Select="COUNT")
    if response.get("Count", 0) > 0:
        count = table.scan(Select="COUNT").get("Count", 0)
        print(f"  ✅ Benefits table already has {count} packages — skipping seed")
        return

    # Import and run the seed
    import importlib.util as ilu
    spec = ilu.spec_from_file_location("seed_benefits", str(Path(__file__).parent / "seed_benefits.py"))
    mod = ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.seed_benefits()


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

    # Benefits table (PM-JAY HBP packages)
    just_created = create_table_if_not_exists(
        BENEFITS_TABLE,
        key_schema=[{"AttributeName": "packageCode", "KeyType": "HASH"}],
        attribute_definitions=[
            {"AttributeName": "packageCode", "AttributeType": "S"},
        ],
    )

    print("\n🪣 S3 Buckets:")
    create_s3_bucket_if_not_exists(AUDIO_BUCKET)

    # Create documents bucket (used by the backend to store uploaded medical documents)
    docs_bucket = os.getenv("S3_DOCUMENTS_BUCKET", "")
    if not docs_bucket and ACCOUNT_ID:
        docs_bucket = f"sevasetu-documents-dev-{ACCOUNT_ID}"
    if docs_bucket:
        create_s3_bucket_if_not_exists(docs_bucket)

    # Seed PM-JAY benefits if the table is empty
    print("\n🌱 PM-JAY Benefits:")
    _seed_benefits_if_empty()

    print("\n✅ All resources ready!\n")


if __name__ == "__main__":
    main()
