"""Amazon OpenSearch service for PM-JAY benefit registry."""

import os
import json
import logging
from typing import List, Dict, Any, Optional
from opensearchpy import OpenSearch, RequestsHttpConnection
from requests_aws4auth import AWS4Auth
import boto3

from .models import Benefit, MedicalCodes

logger = logging.getLogger(__name__)


class OpenSearchService:
    """Service for interacting with Amazon OpenSearch benefit registry."""
    
    def __init__(
        self,
        endpoint: Optional[str] = None,
        region_name: str = "us-east-1",
        index_name: str = "pmjay-benefits"
    ):
        """Initialize OpenSearch service.
        
        Args:
            endpoint: OpenSearch domain endpoint
            region_name: AWS region
            index_name: Index name for PM-JAY benefits
        """
        self.endpoint = endpoint or os.getenv("OPENSEARCH_ENDPOINT")
        self.region_name = region_name
        self.index_name = index_name
        
        # Enable mock mode for development (default: false for production)
        self.mock_mode = os.getenv("MOCK_MODE", "false").lower() == "true"
        
        if not self.endpoint and not self.mock_mode:
            raise ValueError("OpenSearch endpoint must be provided via parameter or OPENSEARCH_ENDPOINT env var")
        
        if self.mock_mode:
            logger.info("🔧 Running in MOCK MODE - using sample data instead of OpenSearch")
            self._init_mock_data()
            return
        
        # Set up AWS authentication
        credentials = boto3.Session().get_credentials()
        self.awsauth = AWS4Auth(
            credentials.access_key,
            credentials.secret_key,
            region_name,
            'es',
            session_token=credentials.token
        )
        
        # Initialize OpenSearch client
        self.client = OpenSearch(
            hosts=[{'host': self.endpoint.replace('https://', ''), 'port': 443}],
            http_auth=self.awsauth,
            use_ssl=True,
            verify_certs=True,
            connection_class=RequestsHttpConnection
        )
        
        # Initialize Bedrock client for embeddings
        self.bedrock_runtime = boto3.client(
            service_name='bedrock-runtime',
            region_name=region_name
        )
    
    async def search_benefits_by_codes(
        self,
        codes: MedicalCodes,
        max_results: int = 20
    ) -> Dict[str, List[Benefit]]:
        """Search for benefits matching medical codes.
        
        Args:
            codes: Medical codes to search for
            max_results: Maximum number of results per category
            
        Returns:
            Dictionary with 'direct_matches' and 'related_benefits' lists
        """
        # Use mock data if in mock mode
        if self.mock_mode:
            return self._mock_search_benefits(codes, max_results)
        
        direct_matches: List[Benefit] = []
        related_benefits: List[Benefit] = []
        
        # Build search query for direct matches
        must_clauses = []
        
        if codes.icd10_codes:
            must_clauses.append({
                "terms": {"icd10_mapping": codes.icd10_codes}
            })
        
        if codes.snomed_codes:
            must_clauses.append({
                "terms": {"snomed_mapping": codes.snomed_codes}
            })
        
        if codes.procedure_codes:
            must_clauses.append({
                "terms": {"procedure_code": codes.procedure_codes}
            })
        
        # Search for direct matches
        if must_clauses:
            query = {
                "bool": {
                    "should": must_clauses,
                    "minimum_should_match": 1
                }
            }
            
            try:
                response = self.client.search(
                    index=self.index_name,
                    body={
                        "query": query,
                        "size": max_results
                    }
                )
                
                for hit in response['hits']['hits']:
                    benefit = self._parse_benefit(hit['_source'])
                    direct_matches.append(benefit)
                
            except Exception as e:
                logger.error(f"Error searching OpenSearch: {e}")
        
        # Search for related benefits using semantic search
        if codes.icd10_codes or codes.snomed_codes:
            # Create search text from codes
            search_text = " ".join(codes.icd10_codes + codes.snomed_codes)
            related = await self._semantic_search(search_text, max_results=10)
            
            # Filter out direct matches
            direct_package_codes = {b.package_code for b in direct_matches}
            related_benefits = [
                b for b in related 
                if b.package_code not in direct_package_codes
            ]
        
        return {
            "direct_matches": direct_matches,
            "related_benefits": related_benefits
        }
    
    async def _semantic_search(
        self,
        query_text: str,
        max_results: int = 10
    ) -> List[Benefit]:
        """Perform semantic search using vector embeddings.
        
        Args:
            query_text: Text to search for
            max_results: Maximum number of results
            
        Returns:
            List of matching benefits
        """
        try:
            # Generate embedding for query using Amazon Bedrock
            embedding = self._generate_embedding(query_text)
            
            # Perform k-NN search
            query = {
                "size": max_results,
                "query": {
                    "knn": {
                        "procedure_embedding": {
                            "vector": embedding,
                            "k": max_results
                        }
                    }
                }
            }
            
            response = self.client.search(
                index=self.index_name,
                body=query
            )
            
            benefits = []
            for hit in response['hits']['hits']:
                benefit = self._parse_benefit(hit['_source'])
                benefits.append(benefit)
            
            return benefits
            
        except Exception as e:
            print(f"Error in semantic search: {e}")
            return []
    
    async def search_similar_procedures(
        self,
        procedure_name: str,
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """Search for similar procedures using semantic search.
        
        Args:
            procedure_name: Procedure name to find alternatives for
            max_results: Maximum number of results
            
        Returns:
            List of similar procedures with similarity scores
        """
        try:
            # Generate embedding for procedure name
            embedding = self._generate_embedding(procedure_name)
            
            # Perform k-NN search with score
            query = {
                "size": max_results,
                "query": {
                    "knn": {
                        "procedure_embedding": {
                            "vector": embedding,
                            "k": max_results
                        }
                    }
                }
            }
            
            response = self.client.search(
                index=self.index_name,
                body=query
            )
            
            results = []
            for hit in response['hits']['hits']:
                benefit = self._parse_benefit(hit['_source'])
                results.append({
                    "benefit": benefit,
                    "similarity_score": hit['_score'] / 100.0  # Normalize score
                })
            
            return results
            
        except Exception as e:
            print(f"Error searching similar procedures: {e}")
            return []
    
    def _generate_embedding(self, text: str) -> List[float]:
        """Generate vector embedding using Amazon Bedrock.
        
        Args:
            text: Text to generate embedding for
            
        Returns:
            Vector embedding
        """
        try:
            # Use Amazon Titan Embeddings model
            response = self.bedrock_runtime.invoke_model(
                modelId='amazon.titan-embed-text-v1',
                body=json.dumps({
                    "inputText": text
                })
            )
            
            response_body = json.loads(response['body'].read())
            embedding = response_body['embedding']
            
            return embedding
            
        except Exception as e:
            print(f"Error generating embedding: {e}")
            # Return zero vector as fallback
            return [0.0] * 1536  # Titan embeddings are 1536 dimensions
    
    def _parse_benefit(self, source: Dict[str, Any]) -> Benefit:
        """Parse OpenSearch document into Benefit model.
        
        Args:
            source: OpenSearch document source
            
        Returns:
            Benefit model instance
        """
        return Benefit(
            package_code=source.get('package_code', ''),
            package_name=source.get('package_name', ''),
            procedure_code=source.get('procedure_code', ''),
            procedure_name=source.get('procedure_name', ''),
            package_rate=float(source.get('package_rate', 0)),
            pre_auth_required=source.get('pre_auth_required', False),
            follow_up_days=source.get('follow_up_days', 0),
            hospital_tier=source.get('hospital_tier', 'secondary'),
            specialty=source.get('specialty', ''),
            eligibility_criteria=source.get('eligibility_criteria', []),
            icd10_mapping=source.get('icd10_mapping', []),
            snomed_mapping=source.get('snomed_mapping', []),
            restrictions=source.get('restrictions'),
            implant_data=source.get('implant_data')
        )
    
    async def ensure_index_exists(self):
        """Ensure the PM-JAY benefits index exists with proper mappings."""
        if self.client.indices.exists(index=self.index_name):
            return
        
        # Create index with mappings for vector search
        index_body = {
            "settings": {
                "index": {
                    "knn": True,
                    "knn.algo_param.ef_search": 512
                }
            },
            "mappings": {
                "properties": {
                    "package_code": {"type": "keyword"},
                    "package_name": {"type": "text"},
                    "procedure_code": {"type": "keyword"},
                    "procedure_name": {"type": "text"},
                    "package_rate": {"type": "float"},
                    "pre_auth_required": {"type": "boolean"},
                    "follow_up_days": {"type": "integer"},
                    "hospital_tier": {"type": "keyword"},
                    "specialty": {"type": "keyword"},
                    "eligibility_criteria": {"type": "text"},
                    "icd10_mapping": {"type": "keyword"},
                    "snomed_mapping": {"type": "keyword"},
                    "restrictions": {"type": "object"},
                    "implant_data": {"type": "object"},
                    "procedure_embedding": {
                        "type": "knn_vector",
                        "dimension": 1536,
                        "method": {
                            "name": "hnsw",
                            "space_type": "cosinesimil",
                            "engine": "nmslib"
                        }
                    }
                }
            }
        }
        
        self.client.indices.create(index=self.index_name, body=index_body)
    
    async def index_benefit(self, benefit: Benefit):
        """Index a benefit document with vector embedding.
        
        Args:
            benefit: Benefit to index
        """
        # Generate embedding for procedure name
        embedding = self._generate_embedding(
            f"{benefit.procedure_name} {benefit.package_name}"
        )
        
        # Prepare document
        doc = benefit.model_dump()
        doc['procedure_embedding'] = embedding
        
        # Index document
        self.client.index(
            index=self.index_name,
            id=benefit.package_code,
            body=doc
        )

    
    def _init_mock_data(self):
        """Initialize mock PM-JAY benefit data for development."""
        self.mock_benefits = [
            Benefit(
                package_code="PKG001",
                package_name="Diabetes Management Package",
                procedure_code="PROC001",
                procedure_name="Diabetes Consultation and Management",
                package_rate=5000.0,
                pre_auth_required=False,
                follow_up_days=30,
                hospital_tier="secondary",
                specialty="Endocrinology",
                eligibility_criteria=["PM-JAY enrolled", "Age 18+"],
                icd10_mapping=["E11.9", "E11.0", "E11.2"],
                snomed_mapping=["44054006"],
                restrictions={"age_limit": {"min": 18, "max": 80}}
            ),
            Benefit(
                package_code="PKG002",
                package_name="Hypertension Management",
                procedure_code="PROC002",
                procedure_name="Hypertension Treatment Package",
                package_rate=3000.0,
                pre_auth_required=False,
                follow_up_days=30,
                hospital_tier="primary",
                specialty="Cardiology",
                eligibility_criteria=["PM-JAY enrolled"],
                icd10_mapping=["I10", "I11.9"],
                snomed_mapping=["38341003"],
                restrictions={}
            ),
            Benefit(
                package_code="PKG003",
                package_name="Cataract Surgery",
                procedure_code="PROC003",
                procedure_name="Cataract Surgery with IOL",
                package_rate=15000.0,
                pre_auth_required=True,
                follow_up_days=90,
                hospital_tier="secondary",
                specialty="Ophthalmology",
                eligibility_criteria=["PM-JAY enrolled", "Age 40+"],
                icd10_mapping=["H25.9", "H26.9"],
                snomed_mapping=["193570009"],
                restrictions={"age_limit": {"min": 40}}
            ),
            Benefit(
                package_code="PKG004",
                package_name="Knee Replacement Surgery",
                procedure_code="PROC004",
                procedure_name="Total Knee Replacement",
                package_rate=120000.0,
                pre_auth_required=True,
                follow_up_days=180,
                hospital_tier="tertiary",
                specialty="Orthopedics",
                eligibility_criteria=["PM-JAY enrolled", "Age 50+", "Severe arthritis"],
                icd10_mapping=["M17.9", "M17.0"],
                snomed_mapping=["239872002"],
                restrictions={"age_limit": {"min": 50}}
            ),
            Benefit(
                package_code="PKG005",
                package_name="Cardiac Bypass Surgery",
                procedure_code="PROC005",
                procedure_name="Coronary Artery Bypass Graft",
                package_rate=200000.0,
                pre_auth_required=True,
                follow_up_days=365,
                hospital_tier="tertiary",
                specialty="Cardiothoracic Surgery",
                eligibility_criteria=["PM-JAY enrolled", "Cardiac evaluation required"],
                icd10_mapping=["I25.1", "I25.5"],
                snomed_mapping=["232717009"],
                restrictions={}
            )
        ]
        logger.info(f"✅ Loaded {len(self.mock_benefits)} mock PM-JAY benefits")
    
    async def search_benefits_by_codes(
        self,
        codes: MedicalCodes,
        max_results: int = 20
    ) -> Dict[str, List[Benefit]]:
        """Search for benefits matching medical codes."""
        if self.mock_mode:
            return self._mock_search_benefits(codes, max_results)
        
        # Original implementation continues...
        direct_matches: List[Benefit] = []
        related_benefits: List[Benefit] = []
        
        # Build search query for direct matches
        must_clauses = []
        
        if codes.icd10_codes:
            must_clauses.append({
                "terms": {"icd10_mapping": codes.icd10_codes}
            })
        
        if codes.snomed_codes:
            must_clauses.append({
                "terms": {"snomed_mapping": codes.snomed_codes}
            })
        
        if codes.procedure_codes:
            must_clauses.append({
                "terms": {"procedure_code": codes.procedure_codes}
            })
        
        # Search for direct matches
        if must_clauses:
            query = {
                "bool": {
                    "should": must_clauses,
                    "minimum_should_match": 1
                }
            }
            
            try:
                response = self.client.search(
                    index=self.index_name,
                    body={
                        "query": query,
                        "size": max_results
                    }
                )
                
                for hit in response['hits']['hits']:
                    benefit = self._parse_benefit(hit['_source'])
                    direct_matches.append(benefit)
                
            except Exception as e:
                logger.error(f"Error searching OpenSearch: {e}")
        
        # Search for related benefits using semantic search
        if codes.icd10_codes or codes.snomed_codes:
            # Create search text from codes
            search_text = " ".join(codes.icd10_codes + codes.snomed_codes)
            related = await self._semantic_search(search_text, max_results=10)
            
            # Filter out direct matches
            direct_package_codes = {b.package_code for b in direct_matches}
            related_benefits = [
                b for b in related 
                if b.package_code not in direct_package_codes
            ]
        
        return {
            "direct_matches": direct_matches,
            "related_benefits": related_benefits
        }
    
    def _mock_search_benefits(
        self,
        codes: MedicalCodes,
        max_results: int = 20
    ) -> Dict[str, List[Benefit]]:
        """Mock implementation of benefit search."""
        direct_matches = []
        related_benefits = []
        
        # Search for direct matches in mock data
        for benefit in self.mock_benefits:
            # Check ICD-10 codes
            if codes.icd10_codes:
                if any(code in benefit.icd10_mapping for code in codes.icd10_codes):
                    direct_matches.append(benefit)
                    continue
            
            # Check SNOMED codes
            if codes.snomed_codes:
                if any(code in benefit.snomed_mapping for code in codes.snomed_codes):
                    direct_matches.append(benefit)
                    continue
            
            # Check procedure codes
            if codes.procedure_codes:
                if benefit.procedure_code in codes.procedure_codes:
                    direct_matches.append(benefit)
                    continue
        
        # Add related benefits (benefits not in direct matches)
        direct_codes = {b.package_code for b in direct_matches}
        related_benefits = [
            b for b in self.mock_benefits[:3]
            if b.package_code not in direct_codes
        ]
        
        logger.info(f"🔍 Mock search found {len(direct_matches)} direct matches, {len(related_benefits)} related")
        
        return {
            "direct_matches": direct_matches[:max_results],
            "related_benefits": related_benefits[:max_results]
        }
    
    async def search_similar_procedures(
        self,
        procedure_name: str,
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """Search for similar procedures."""
        if self.mock_mode:
            return self._mock_similar_procedures(procedure_name, max_results)
        
        # Original implementation continues...
        try:
            # Generate embedding for procedure name
            embedding = self._generate_embedding(procedure_name)
            
            # Perform k-NN search with score
            query = {
                "size": max_results,
                "query": {
                    "knn": {
                        "procedure_embedding": {
                            "vector": embedding,
                            "k": max_results
                        }
                    }
                }
            }
            
            response = self.client.search(
                index=self.index_name,
                body=query
            )
            
            results = []
            for hit in response['hits']['hits']:
                benefit = self._parse_benefit(hit['_source'])
                results.append({
                    "benefit": benefit,
                    "similarity_score": hit['_score'] / 100.0  # Normalize score
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching similar procedures: {e}")
            return []
    
    def _mock_similar_procedures(
        self,
        procedure_name: str,
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """Mock implementation of similar procedure search."""
        # Simple keyword matching for mock
        results = []
        query_lower = procedure_name.lower()
        
        for benefit in self.mock_benefits:
            # Calculate simple similarity score based on keyword overlap
            benefit_text = f"{benefit.procedure_name} {benefit.package_name}".lower()
            
            # Count matching words
            query_words = set(query_lower.split())
            benefit_words = set(benefit_text.split())
            common_words = query_words & benefit_words
            
            if common_words:
                similarity = len(common_words) / max(len(query_words), len(benefit_words))
                results.append({
                    "benefit": benefit,
                    "similarity_score": similarity
                })
        
        # Sort by similarity score
        results.sort(key=lambda x: x['similarity_score'], reverse=True)
        
        logger.info(f"🔍 Mock similar search found {len(results)} results for '{procedure_name}'")
        
        return results[:max_results]
