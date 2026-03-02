# Requirements Document

## Introduction

This document specifies requirements for integrating the SevaSetu Healthcare AI system with real AWS services. The current implementation uses mock/local implementations that must be replaced with production-ready AWS service integrations including Amazon Textract, Comprehend Medical, OpenSearch, Bedrock, Polly, Cognito, S3, and supporting infrastructure services.

## Glossary

- **Lipi_Scan_Server**: MCP server component that processes handwritten medical documents
- **Scheme_Sarthi_Server**: MCP server component that searches government healthcare benefit schemes
- **Sanskriti_Liaison_Server**: MCP server component that provides multilingual translation and voice synthesis
- **Dashboard**: Web-based user interface for the SevaSetu Healthca