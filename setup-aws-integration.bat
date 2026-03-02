@echo off
REM SevaSetu AWS Integration Setup Script for Windows
REM This script helps configure AWS services for SevaSetu

echo ==========================================
echo SevaSetu AWS Integration Setup
echo ==========================================
echo.

REM Check if AWS CLI is installed
where aws >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] AWS CLI not found
    echo Please install AWS CLI: https://aws.amazon.com/cli/
    exit /b 1
)

echo [OK] AWS CLI found

REM Check AWS credentials
aws sts get-caller-identity >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] AWS credentials not configured
    echo Please run: aws configure
    exit /b 1
)

for /f "tokens=*" %%i in ('aws sts get-caller-identity --query Account --output text') do set ACCOUNT_ID=%%i
for /f "tokens=*" %%i in ('aws configure get region') do set REGION=%%i
if "%REGION%"=="" set REGION=us-east-1

echo [OK] AWS credentials configured
echo   Account: %ACCOUNT_ID%
echo   Region: %REGION%
echo.

REM Step 1: Check Bedrock model access
echo ==========================================
echo Step 1: Checking Bedrock Model Access
echo ==========================================

echo Checking Claude 3 Sonnet access...
aws bedrock list-foundation-models --region %REGION% --query "modelSummaries[?modelId=='anthropic.claude-3-sonnet-20240229-v1:0']" --output text >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    echo [OK] Claude 3 Sonnet available
) else (
    echo [WARNING] Claude 3 Sonnet not available
    echo   Please request access in AWS Console -^> Bedrock -^> Model access
)

echo Checking Titan Embeddings access...
aws bedrock list-foundation-models --region %REGION% --query "modelSummaries[?modelId=='amazon.titan-embed-text-v1']" --output text >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    echo [OK] Titan Embeddings available
) else (
    echo [WARNING] Titan Embeddings not available
    echo   Please request access in AWS Console -^> Bedrock -^> Model access
)

echo.

REM Step 2: Deploy infrastructure
echo ==========================================
echo Step 2: Infrastructure Deployment
echo ==========================================

set /p DEPLOY="Deploy CDK infrastructure? (y/n): "
if /i "%DEPLOY%"=="y" (
    echo Bootstrapping CDK if needed...
    cd infrastructure
    call npm install
    
    REM Bootstrap CDK
    call cdk bootstrap aws://%ACCOUNT_ID%/%REGION%
    
    echo.
    echo Deploying Document Ingestion Stack...
    call cdk deploy SevasetuDocumentIngestionStack-dev --require-approval never
    
    echo.
    echo Deploying OpenSearch Stack...
    echo [NOTE] This will take 15-20 minutes
    call cdk deploy SevasetuOpenSearchStack-dev --require-approval never
    
    cd ..
    
    echo [OK] Infrastructure deployed
) else (
    echo Skipping infrastructure deployment
)

echo.

REM Step 3: Get OpenSearch endpoint
echo ==========================================
echo Step 3: OpenSearch Configuration
echo ==========================================

for /f "tokens=*" %%i in ('aws cloudformation describe-stacks --stack-name SevasetuOpenSearchStack-dev --query "Stacks[0].Outputs[?OutputKey=='OpenSearchDomainEndpoint'].OutputValue" --output text 2^>nul') do set OPENSEARCH_ENDPOINT=%%i

if not "%OPENSEARCH_ENDPOINT%"=="" (
    echo [OK] OpenSearch endpoint found
    echo   Endpoint: %OPENSEARCH_ENDPOINT%
    
    REM Update .env file
    echo.
    echo Updating sarthi-registry-server/.env...
    powershell -Command "(Get-Content mcp-servers\sarthi-registry-server\.env) -replace 'OPENSEARCH_ENDPOINT=.*', 'OPENSEARCH_ENDPOINT=%OPENSEARCH_ENDPOINT%' | Set-Content mcp-servers\sarthi-registry-server\.env"
    echo [OK] Configuration updated
) else (
    echo [WARNING] OpenSearch endpoint not found
    echo   Please deploy the OpenSearch stack first
)

echo.

REM Step 4: Update environment files
echo ==========================================
echo Step 4: Environment Configuration
echo ==========================================

echo Disabling mock mode in all services...

REM Update lipi-scan-server
powershell -Command "(Get-Content mcp-servers\lipi-scan-server\.env) -replace 'MOCK_MODE=true', 'MOCK_MODE=false' | Set-Content mcp-servers\lipi-scan-server\.env"

REM Update sanskriti-liaison-server
powershell -Command "(Get-Content mcp-servers\sanskriti-liaison-server\.env) -replace 'MOCK_MODE=true', 'MOCK_MODE=false' | Set-Content mcp-servers\sanskriti-liaison-server\.env"

REM Update sarthi-registry-server
powershell -Command "(Get-Content mcp-servers\sarthi-registry-server\.env) -replace 'MOCK_MODE=true', 'MOCK_MODE=false' | Set-Content mcp-servers\sarthi-registry-server\.env"

echo [OK] Mock mode disabled

echo.

REM Step 5: Load sample data
echo ==========================================
echo Step 5: Load PM-JAY Benefit Data
echo ==========================================

if not "%OPENSEARCH_ENDPOINT%"=="" (
    set /p LOADDATA="Load sample PM-JAY benefit data? (y/n): "
    if /i "!LOADDATA!"=="y" (
        cd mcp-servers\sarthi-registry-server
        
        REM Set environment variables
        set OPENSEARCH_ENDPOINT=%OPENSEARCH_ENDPOINT%
        set AWS_REGION=%REGION%
        
        echo Loading sample data...
        python scripts\load_sample_data.py
        
        cd ..\..
        echo [OK] Sample data loaded
    ) else (
        echo Skipping data loading
    )
) else (
    echo [WARNING] Skipping data loading OpenSearch not configured
)

echo.

REM Step 6: Test services
echo ==========================================
echo Step 6: Service Testing
echo ==========================================

set /p RUNTESTS="Run service tests? (y/n): "
if /i "%RUNTESTS%"=="y" (
    echo Testing Textract service...
    cd mcp-servers\lipi-scan-server
    python -m pytest tests\test_textract_service.py -v
    cd ..\..
    
    echo.
    echo Testing Bedrock translation...
    cd mcp-servers\sanskriti-liaison-server
    python -m pytest tests\test_translation.py -v
    cd ..\..
    
    echo.
    echo Testing OpenSearch...
    cd mcp-servers\sarthi-registry-server
    python scripts\test_mcp_server.py
    cd ..\..
) else (
    echo Skipping tests
)

echo.

REM Summary
echo ==========================================
echo Setup Complete!
echo ==========================================
echo.
echo Next steps:
echo 1. Review AWS_INTEGRATION_GUIDE.md for detailed documentation
echo 2. Start MCP servers: start-servers.bat
echo 3. Start dashboard: cd dashboard ^&^& npm run dev
echo 4. Upload a test medical document to verify integration
echo.
echo Configuration files updated:
echo   - mcp-servers\lipi-scan-server\.env
echo   - mcp-servers\sanskriti-liaison-server\.env
echo   - mcp-servers\sarthi-registry-server\.env
echo.
echo [OK] AWS integration setup complete!

pause
