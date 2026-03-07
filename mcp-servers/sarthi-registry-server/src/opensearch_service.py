"""PM-JAY benefit registry backed by DynamoDB.

Replaces the OpenSearch implementation with DynamoDB for simpler, cost-free
benefit search. Keeps the same public interface so main.py requires no changes.
"""

import os
import logging
from decimal import Decimal
from typing import List, Dict, Any, Optional

import boto3

from .models import Benefit, MedicalCodes

logger = logging.getLogger(__name__)


def _deser(value):
    """Recursively convert DynamoDB Decimal types to int/float for JSON compat."""
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, dict):
        return {k: _deser(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_deser(i) for i in value]
    return value


class OpenSearchService:
    """PM-JAY benefit search service backed by DynamoDB (drop-in replacement)."""

    def __init__(
        self,
        endpoint: Optional[str] = None,
        region_name: str = "us-east-1",
        index_name: str = "pmjay-benefits",
    ):
        self.region_name = region_name
        self.table_name = os.getenv("DYNAMODB_BENEFITS_TABLE", "sevasetu-benefits")

        # MOCK_MODE=true keeps hardcoded fallback data (used if DynamoDB unavailable)
        self.mock_mode = os.getenv("MOCK_MODE", "false").lower() == "true"

        if self.mock_mode:
            logger.info("🔧 Benefits service: MOCK MODE (5 hardcoded benefits)")
            self._init_mock_data()
            return

        dynamodb = boto3.resource("dynamodb", region_name=region_name)
        self.table = dynamodb.Table(self.table_name)
        logger.info(f"✅ Benefits service: DynamoDB table '{self.table_name}'")

    # ── Public interface (same as before) ─────────────────────────────────────

    async def search_benefits_by_codes(
        self,
        codes: MedicalCodes,
        max_results: int = 20,
    ) -> Dict[str, List[Benefit]]:
        """Search for PM-JAY benefits matching the given medical codes.

        Performs ICD-10 prefix matching (E11 matches E11, E11.0, E11.9 etc.)
        and falls back to keyword matching when few direct matches are found.

        Returns:
            {"direct_matches": [...], "related_benefits": [...]}
        """
        if self.mock_mode:
            return self._mock_search_benefits(codes, max_results)

        icd10_query = [c.upper() for c in (codes.icd10_codes or [])]
        snomed_query = list(codes.snomed_codes or [])

        # Load all benefits (table is small — ~100 rows, ~50 KB total)
        items = self._scan_all()

        direct_matches: List[Benefit] = []
        seen: set = set()

        for item in items:
            item_codes = [c.upper() for c in item.get("icd10Mapping", [])]
            matched = False

            # ICD-10 prefix match: "E11" matches "E11", "E11.0", "E11.9", etc.
            for qc in icd10_query:
                for ic in item_codes:
                    if ic == qc or ic.startswith(qc + ".") or qc.startswith(ic + "."):
                        matched = True
                        break
                if matched:
                    break

            # SNOMED exact match
            if not matched and snomed_query:
                item_snomed = item.get("snomedMapping", [])
                if any(s in item_snomed for s in snomed_query):
                    matched = True

            if matched and item["packageCode"] not in seen:
                seen.add(item["packageCode"])
                direct_matches.append(self._item_to_benefit(item))

        direct_matches = direct_matches[:max_results]

        # Related: keyword fallback when few direct matches
        related: List[Benefit] = []
        if len(direct_matches) < 3 and icd10_query:
            for item in items:
                if item["packageCode"] in seen:
                    continue
                item_kw = [k.lower() for k in item.get("keywords", [])]
                if any(
                    any(qk in ik for ik in item_kw)
                    for qk in [c.lower() for c in icd10_query]
                ):
                    related.append(self._item_to_benefit(item))
                    seen.add(item["packageCode"])
                    if len(related) >= 5:
                        break

        logger.info(
            f"🔍 Benefit search: {len(direct_matches)} direct, {len(related)} related "
            f"(ICD-10 codes: {icd10_query})"
        )

        return {
            "direct_matches": direct_matches,
            "related_benefits": related[:5],
        }

    async def search_similar_procedures(
        self,
        procedure_name: str,
        max_results: int = 10,
    ) -> List[Dict[str, Any]]:
        """Keyword search for similar procedures."""
        if self.mock_mode:
            return self._mock_similar_procedures(procedure_name, max_results)

        items = self._scan_all()
        query_lower = procedure_name.lower()
        results = []

        for item in items:
            name_lower = item.get("procedureName", "").lower()
            pkg_lower = item.get("packageName", "").lower()
            score = 0.0
            if query_lower in name_lower:
                score = 0.9
            elif query_lower in pkg_lower:
                score = 0.7
            elif any(kw in query_lower for kw in item.get("keywords", [])):
                score = 0.5

            if score > 0:
                b = self._item_to_benefit(item)
                results.append({
                    "benefit": b,
                    "similarity_score": score,
                })

        results.sort(key=lambda x: x["similarity_score"], reverse=True)
        return results[:max_results]

    # ── Private helpers ────────────────────────────────────────────────────────

    def _scan_all(self) -> List[dict]:
        """Scan the entire benefits table and return deserialized items."""
        try:
            response = self.table.scan()
            items = [_deser(i) for i in response.get("Items", [])]
            while "LastEvaluatedKey" in response:
                response = self.table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
                items.extend(_deser(i) for i in response.get("Items", []))
            return items
        except Exception as e:
            logger.warning(
                f"Benefits table scan failed (table may not exist or be inaccessible): {e}. "
                "Returning empty benefits list."
            )
            return []

    def _item_to_benefit(self, item: dict) -> Benefit:
        """Convert a DynamoDB item dict to a Benefit model."""
        return Benefit(
            package_code=item.get("packageCode", ""),
            package_name=item.get("packageName", ""),
            procedure_code=item.get("procedureCode", ""),
            procedure_name=item.get("procedureName", ""),
            package_rate=float(item.get("packageRate", 0)),
            pre_auth_required=bool(item.get("preAuthRequired", False)),
            follow_up_days=int(item.get("followUpDays", 0)),
            hospital_tier=item.get("hospitalTier", "secondary"),
            specialty=item.get("specialty", ""),
            eligibility_criteria=item.get("eligibilityCriteria", []),
            icd10_mapping=item.get("icd10Mapping", []),
            snomed_mapping=item.get("snomedMapping", []),
            restrictions=item.get("restrictions"),
            implant_data=item.get("implantData"),
        )

    # ── Mock fallback (only used when MOCK_MODE=true) ─────────────────────────

    def _init_mock_data(self):
        """5-benefit hardcoded fallback — only active when MOCK_MODE=true."""
        self.mock_benefits = [
            Benefit(
                package_code="PKG001", package_name="Diabetes Management Package",
                procedure_code="PROC001", procedure_name="Diabetes Consultation and Management",
                package_rate=5000.0, pre_auth_required=False, follow_up_days=30,
                hospital_tier="secondary", specialty="Endocrinology",
                eligibility_criteria=["PM-JAY enrolled", "Age 18+"],
                icd10_mapping=["E11.9", "E11.0", "E11.2"],
                snomed_mapping=["44054006"],
                restrictions={"age_limit": {"min": 18}},
            ),
            Benefit(
                package_code="PKG002", package_name="Hypertension Management",
                procedure_code="PROC002", procedure_name="Hypertension Treatment Package",
                package_rate=3000.0, pre_auth_required=False, follow_up_days=30,
                hospital_tier="primary", specialty="Cardiology",
                eligibility_criteria=["PM-JAY enrolled"],
                icd10_mapping=["I10", "I11.9"],
                snomed_mapping=["38341003"],
                restrictions={},
            ),
            Benefit(
                package_code="PKG003", package_name="Cataract Surgery",
                procedure_code="PROC003", procedure_name="Cataract Surgery with IOL",
                package_rate=15000.0, pre_auth_required=True, follow_up_days=90,
                hospital_tier="secondary", specialty="Ophthalmology",
                eligibility_criteria=["PM-JAY enrolled", "Age 40+"],
                icd10_mapping=["H25.9", "H26.9"],
                snomed_mapping=["193570009"],
                restrictions={"age_limit": {"min": 40}},
            ),
            Benefit(
                package_code="PKG004", package_name="Knee Replacement Surgery",
                procedure_code="PROC004", procedure_name="Total Knee Replacement",
                package_rate=120000.0, pre_auth_required=True, follow_up_days=180,
                hospital_tier="tertiary", specialty="Orthopedics",
                eligibility_criteria=["PM-JAY enrolled", "Age 50+"],
                icd10_mapping=["M17.9", "M17.0"],
                snomed_mapping=["239872002"],
                restrictions={"age_limit": {"min": 50}},
            ),
            Benefit(
                package_code="PKG005", package_name="Cardiac Bypass Surgery",
                procedure_code="PROC005", procedure_name="Coronary Artery Bypass Graft",
                package_rate=200000.0, pre_auth_required=True, follow_up_days=365,
                hospital_tier="tertiary", specialty="Cardiothoracic Surgery",
                eligibility_criteria=["PM-JAY enrolled", "Cardiac evaluation required"],
                icd10_mapping=["I25.1", "I25.5"],
                snomed_mapping=["232717009"],
                restrictions={},
            ),
        ]

    def _mock_search_benefits(self, codes: MedicalCodes, max_results: int) -> Dict[str, List[Benefit]]:
        direct_matches, related_benefits = [], []
        for benefit in self.mock_benefits:
            if (codes.icd10_codes and any(c in benefit.icd10_mapping for c in codes.icd10_codes)) or \
               (codes.snomed_codes and any(c in benefit.snomed_mapping for c in codes.snomed_codes)):
                direct_matches.append(benefit)
        direct_codes = {b.package_code for b in direct_matches}
        related_benefits = [b for b in self.mock_benefits[:3] if b.package_code not in direct_codes]
        return {"direct_matches": direct_matches[:max_results], "related_benefits": related_benefits}

    def _mock_similar_procedures(self, procedure_name: str, max_results: int) -> List[Dict[str, Any]]:
        return [{"benefit": b, "similarity_score": 0.5} for b in self.mock_benefits[:max_results]]
