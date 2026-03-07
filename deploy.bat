@echo off
setlocal EnableDelayedExpansion
title SevaSetu AWS Deployment

echo.
echo  ============================================================
echo   SevaSetu - Full AWS Deployment Script
echo   Backend: AWS App Runner   Frontend: S3 + CloudFront
echo  ============================================================
echo.

REM ── 0. Prerequisites check ────────────────────────────────────────────────────
where aws >nul 2>&1 || (echo [ERROR] AWS CLI not found. Install from https://aws.amazon.com/cli/ && exit /b 1)
where docker >nul 2>&1 || (echo [ERROR] Docker not found. Install Docker Desktop from https://www.docker.com/ && exit /b 1)
where node >nul 2>&1 || (echo [ERROR] Node.js not found. Install from https://nodejs.org/ && exit /b 1)
where npm >nul 2>&1 || (echo [ERROR] npm not found. && exit /b 1)

REM ── 1. Get AWS account info ───────────────────────────────────────────────────
echo [1/9] Retrieving AWS account information...
for /f "delims=" %%i in ('aws sts get-caller-identity --query Account --output text 2^>^&1') do set AWS_ACCOUNT=%%i
for /f "delims=" %%i in ('aws configure get region 2^>^&1') do set AWS_REGION=%%i

if "!AWS_ACCOUNT!"=="" (
    echo [ERROR] Could not get AWS account. Run: aws configure
    exit /b 1
)
if "!AWS_REGION!"=="" set AWS_REGION=us-east-1

echo     Account: !AWS_ACCOUNT!
echo     Region : !AWS_REGION!
echo.

set ECR_URI=!AWS_ACCOUNT!.dkr.ecr.!AWS_REGION!.amazonaws.com/sevasetu-backend-dev
set ENV=dev

REM ── 2. Install and build CDK TypeScript ───────────────────────────────────────
echo [2/9] Building CDK TypeScript...
echo     Installing dependencies (may take 1-2 minutes)...
cd /d "%~dp0"
call npm install --no-audit --no-fund
echo     Compiling TypeScript...
call npm run build
if errorlevel 1 (echo [ERROR] CDK TypeScript build failed — check errors above && exit /b 1)
echo     CDK build OK
echo.

REM ── 3. Bootstrap CDK (safe to re-run) ────────────────────────────────────────
echo [3/10] Bootstrapping CDK (one-time setup)...
call npx cdk bootstrap aws://!AWS_ACCOUNT!/!AWS_REGION! --context environment=!ENV! 2>&1
echo     CDK bootstrap complete
echo.

REM ── 3b. Create / verify AWS resources (DynamoDB tables + S3 buckets) ──────────
echo [3b/10] Setting up DynamoDB tables and S3 buckets...
where python >nul 2>&1 && (set AWS_ACCOUNT_ID=!AWS_ACCOUNT! && set S3_DOCUMENTS_BUCKET=sevasetu-documents-dev-!AWS_ACCOUNT! && python backend\setup_resources.py) || (echo [WARN] Python not found — skipping resource setup. Run: python backend\setup_resources.py manually)
echo.

REM ── 4. Deploy ECR stack (creates Docker image repository) ─────────────────────
echo [4/10] Deploying ECR repository stack...
call npx cdk deploy SevasetuECRStack-!ENV! --context environment=!ENV! --require-approval never
if errorlevel 1 (echo [ERROR] ECR stack deployment failed && exit /b 1)
echo     ECR repository created
echo.

REM ── 5. Build and push Docker image ────────────────────────────────────────────
echo [5/10] Building and pushing Docker image...
echo     ECR URI: !ECR_URI!

REM Login to ECR
for /f "delims=" %%p in ('aws ecr get-login-password --region !AWS_REGION!') do (
    docker login --username AWS --password %%p !AWS_ACCOUNT!.dkr.ecr.!AWS_REGION!.amazonaws.com
)
if errorlevel 1 (echo [ERROR] ECR login failed && exit /b 1)

REM Build image
echo     Building Docker image (this takes 3-5 minutes)...
docker build -t sevasetu-backend-!ENV! .
if errorlevel 1 (echo [ERROR] Docker build failed && exit /b 1)

REM Tag and push
docker tag sevasetu-backend-!ENV!:latest !ECR_URI!:latest
docker push !ECR_URI!:latest
if errorlevel 1 (echo [ERROR] Docker push failed && exit /b 1)
echo     Docker image pushed to ECR
echo.

REM ── 6. Deploy App Runner stack ────────────────────────────────────────────────
echo [6/10] Deploying App Runner backend service...
set CDK_DEFAULT_ACCOUNT=!AWS_ACCOUNT!
set CDK_DEFAULT_REGION=!AWS_REGION!
call npx cdk deploy SevasetuAppRunnerStack-!ENV! --context environment=!ENV! --require-approval never
if errorlevel 1 (echo [ERROR] App Runner stack deployment failed && exit /b 1)
echo.

REM ── 7. Get App Runner URL ─────────────────────────────────────────────────────
echo [7/10] Retrieving App Runner URL...
aws cloudformation describe-stacks --stack-name SevasetuAppRunnerStack-!ENV! --query "Stacks[0].Outputs[?OutputKey=='ServiceUrl'].OutputValue" --output text > "%TEMP%\sevasetu_backend_url.txt" 2>nul
set /p BACKEND_URL=<"%TEMP%\sevasetu_backend_url.txt"
del "%TEMP%\sevasetu_backend_url.txt" 2>nul

if "!BACKEND_URL!"=="" (
    echo [WARN] Could not auto-detect App Runner URL. Check AWS Console ^> App Runner for the URL.
    set BACKEND_URL=https://REPLACE_WITH_APP_RUNNER_URL
)
if "!BACKEND_URL!"=="None" (
    echo [WARN] App Runner URL not yet available. Check AWS Console ^> App Runner for the URL.
    set BACKEND_URL=https://REPLACE_WITH_APP_RUNNER_URL
)
echo     Backend URL: !BACKEND_URL!
echo.

REM ── 8. Build React frontend ───────────────────────────────────────────────────
echo [8/10] Building React frontend...
cd /d "%~dp0dashboard"
echo     Installing dependencies...
call npm install --no-audit --no-fund
echo     Building with API URL: !BACKEND_URL!
set VITE_API_BASE_URL=!BACKEND_URL!
call npm run build
if errorlevel 1 (echo [ERROR] Frontend build failed && exit /b 1)
echo     Frontend build complete
cd /d "%~dp0"
echo.

REM ── 9. Deploy Frontend Stack + upload to S3 ───────────────────────────────────
echo [9/10] Deploying frontend to S3 + CloudFront...
call npx cdk deploy SevasetuFrontendStack-!ENV! --context environment=!ENV! --require-approval never
if errorlevel 1 (echo [ERROR] Frontend stack deployment failed && exit /b 1)

REM Get S3 bucket name
aws cloudformation describe-stacks --stack-name SevasetuFrontendStack-!ENV! --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" --output text > "%TEMP%\sevasetu_bucket.txt" 2>nul
set /p S3_BUCKET=<"%TEMP%\sevasetu_bucket.txt"
del "%TEMP%\sevasetu_bucket.txt" 2>nul

REM Get CloudFront distribution ID
aws cloudformation describe-stacks --stack-name SevasetuFrontendStack-!ENV! --query "Stacks[0].Outputs[?OutputKey=='DistributionId'].OutputValue" --output text > "%TEMP%\sevasetu_cf_id.txt" 2>nul
set /p CF_DIST_ID=<"%TEMP%\sevasetu_cf_id.txt"
del "%TEMP%\sevasetu_cf_id.txt" 2>nul

REM Get CloudFront URL
aws cloudformation describe-stacks --stack-name SevasetuFrontendStack-!ENV! --query "Stacks[0].Outputs[?OutputKey=='CloudFrontUrl'].OutputValue" --output text > "%TEMP%\sevasetu_cf_url.txt" 2>nul
set /p FRONTEND_URL=<"%TEMP%\sevasetu_cf_url.txt"
del "%TEMP%\sevasetu_cf_url.txt" 2>nul

if not "!S3_BUCKET!"=="" (
    echo     Uploading to S3 bucket: !S3_BUCKET!
    aws s3 sync dashboard/dist s3://!S3_BUCKET! --delete --quiet
    echo     Upload complete
)

if not "!CF_DIST_ID!"=="" (
    echo     Invalidating CloudFront cache...
    aws cloudfront create-invalidation --distribution-id !CF_DIST_ID! --paths "/*" > nul
    echo     Cache invalidated
)

echo.
echo  ============================================================
echo   DEPLOYMENT COMPLETE!
echo  ============================================================
echo.
echo   Backend API  : !BACKEND_URL!
echo   Dashboard    : !FRONTEND_URL!
echo.
echo   Share the Dashboard URL with your users!
echo.
echo   To update the app after code changes:
echo     deploy.bat          (full redeploy)
echo     deploy-frontend.bat (frontend only — faster)
echo  ============================================================
echo.

pause
