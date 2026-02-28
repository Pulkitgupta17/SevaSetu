"""Amazon Textract integration for OCR processing."""

import boto3
from typing import Dict, List, Optional
from botocore.exceptions import ClientError

from .models import ExtractedText, TextRegion


class TextractService:
    """Service for extracting text from documents using Amazon Textract."""
    
    def __init__(self, region_name: str = "us-east-1"):
        """Initialize Textract service.
        
        Args:
            region_name: AWS region for Textract service
        """
        self.textract_client = boto3.client('textract', region_name=region_name)
        self.s3_client = boto3.client('s3', region_name=region_name)
    
    async def extract_text_from_s3(
        self, 
        bucket: str, 
        document_key: str,
        document_id: str
    ) -> ExtractedText:
        """Extract text from a document stored in S3.
        
        Args:
            bucket: S3 bucket name
            document_key: S3 object key
            document_id: Unique document identifier
            
        Returns:
            ExtractedText with extracted content and confidence scores
            
        Raises:
            ClientError: If Textract API call fails
        """
        try:
            # Call Textract to detect document text
            response = self.textract_client.detect_document_text(
                Document={
                    'S3Object': {
                        'Bucket': bucket,
                        'Name': document_key
                    }
                }
            )
            
            # Process Textract response
            return self._process_textract_response(response, document_id)
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            raise Exception(f"Textract error ({error_code}): {error_message}")
    
    async def extract_text_from_bytes(
        self,
        document_bytes: bytes,
        document_id: str
    ) -> ExtractedText:
        """Extract text from document bytes.
        
        Args:
            document_bytes: Document content as bytes
            document_id: Unique document identifier
            
        Returns:
            ExtractedText with extracted content and confidence scores
        """
        try:
            response = self.textract_client.detect_document_text(
                Document={'Bytes': document_bytes}
            )
            
            return self._process_textract_response(response, document_id)
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            raise Exception(f"Textract error ({error_code}): {error_message}")
    
    def _process_textract_response(
        self, 
        response: Dict, 
        document_id: str
    ) -> ExtractedText:
        """Process Textract API response into ExtractedText model.
        
        Args:
            response: Textract API response
            document_id: Document identifier
            
        Returns:
            ExtractedText with processed results
        """
        blocks = response.get('Blocks', [])
        
        # Extract text regions
        regions: List[TextRegion] = []
        full_text_parts: List[str] = []
        confidence_scores: List[float] = []
        
        for block in blocks:
            if block['BlockType'] == 'LINE':
                text = block.get('Text', '')
                confidence = block.get('Confidence', 0.0) / 100.0  # Convert to 0-1 scale
                geometry = block.get('Geometry', {})
                bounding_box = geometry.get('BoundingBox', {})
                page = block.get('Page', 1)
                
                regions.append(TextRegion(
                    text=text,
                    confidence=confidence,
                    bounding_box=bounding_box,
                    page=page
                ))
                
                full_text_parts.append(text)
                confidence_scores.append(confidence)
        
        # Calculate overall confidence
        overall_confidence = (
            sum(confidence_scores) / len(confidence_scores)
            if confidence_scores else 0.0
        )
        
        # Combine all text
        raw_text = '\n'.join(full_text_parts)
        
        return ExtractedText(
            document_id=document_id,
            raw_text=raw_text,
            confidence=overall_confidence,
            regions=regions
        )
    
    def get_document_analysis_status(self, job_id: str) -> Dict:
        """Get status of an asynchronous document analysis job.
        
        Args:
            job_id: Textract job ID
            
        Returns:
            Job status information
        """
        try:
            response = self.textract_client.get_document_analysis(JobId=job_id)
            return {
                'status': response.get('JobStatus'),
                'pages': response.get('DocumentMetadata', {}).get('Pages', 0)
            }
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            raise Exception(f"Failed to get job status ({error_code}): {error_message}")
