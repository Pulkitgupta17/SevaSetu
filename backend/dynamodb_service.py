"""
DynamoDB service helper for SevaSetu backend.
Provides CRUD operations for patients, cases, and documents.
"""

import os
import json
from decimal import Decimal
from typing import Any, Dict, List, Optional

import boto3
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError


def _load_env():
    from pathlib import Path
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, value = line.partition("=")
                    os.environ.setdefault(key.strip(), value.strip())

_load_env()


def _deserialize(obj: Any) -> Any:
    """Convert DynamoDB Decimal types to float/int for JSON serialization."""
    if isinstance(obj, list):
        return [_deserialize(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _deserialize(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        return float(obj) if obj % 1 else int(obj)
    return obj


def _serialize(obj: Any) -> Any:
    """Convert float to Decimal for DynamoDB storage."""
    if isinstance(obj, list):
        return [_serialize(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, float):
        return Decimal(str(obj))
    return obj


class DynamoDBService:
    """DynamoDB CRUD operations for SevaSetu resources."""

    def __init__(self, region_name: str = None):
        region = region_name or os.getenv("AWS_REGION", "us-east-1")
        self.dynamodb = boto3.resource("dynamodb", region_name=region)

        self.patients_table = self.dynamodb.Table(
            os.getenv("DYNAMODB_PATIENTS_TABLE", "sevasetu-patients")
        )
        self.cases_table = self.dynamodb.Table(
            os.getenv("DYNAMODB_CASES_TABLE", "sevasetu-cases")
        )
        self.documents_table = self.dynamodb.Table(
            os.getenv("DYNAMODB_DOCUMENTS_TABLE", "sevasetu-documents")
        )

    # ──────────────────────────── Patients ────────────────────────────

    def put_patient(self, data: Dict) -> Dict:
        self.patients_table.put_item(Item=_serialize(data))
        return data

    def get_patient(self, patient_id: str) -> Optional[Dict]:
        resp = self.patients_table.get_item(Key={"patientId": patient_id})
        item = resp.get("Item")
        return _deserialize(item) if item else None

    def list_patients(self) -> List[Dict]:
        resp = self.patients_table.scan()
        return [_deserialize(i) for i in resp.get("Items", [])]

    def search_patients(self, query: str) -> List[Dict]:
        """Case-insensitive search by name or abhaId."""
        resp = self.patients_table.scan(
            FilterExpression=Attr("name").contains(query) | Attr("abhaId").contains(query)
        )
        return [_deserialize(i) for i in resp.get("Items", [])]

    # ──────────────────────────── Cases ───────────────────────────────

    def put_case(self, data: Dict) -> Dict:
        self.cases_table.put_item(Item=_serialize(data))
        return data

    def get_case(self, patient_id: str) -> Optional[Dict]:
        resp = self.cases_table.get_item(Key={"patientId": patient_id})
        item = resp.get("Item")
        return _deserialize(item) if item else None

    def list_cases(self) -> List[Dict]:
        resp = self.cases_table.scan()
        return [_deserialize(i) for i in resp.get("Items", [])]

    def update_case(self, patient_id: str, updates: Dict) -> Optional[Dict]:
        """Merge updates into an existing case item."""
        existing = self.get_case(patient_id)
        if existing is None:
            return None
        existing.update(updates)
        self.cases_table.put_item(Item=_serialize(existing))
        return existing

    # ──────────────────────────── Documents ───────────────────────────

    def put_document(self, data: Dict) -> Dict:
        self.documents_table.put_item(Item=_serialize(data))
        return data

    def get_document(self, document_id: str) -> Optional[Dict]:
        resp = self.documents_table.get_item(Key={"documentId": document_id})
        item = resp.get("Item")
        return _deserialize(item) if item else None

    def get_documents_for_patient(self, patient_id: str) -> List[Dict]:
        try:
            resp = self.documents_table.query(
                IndexName="patientId-index",
                KeyConditionExpression=Key("patientId").eq(patient_id),
            )
        except Exception:
            # Fallback: full table scan if the GSI doesn't exist yet
            resp = self.documents_table.scan(
                FilterExpression=Attr("patientId").eq(patient_id)
            )
        return [_deserialize(i) for i in resp.get("Items", [])]
