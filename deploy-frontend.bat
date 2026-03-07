@echo off
setlocal EnableDelayedExpansion
title SevaSetu - Frontend Update

echo.
echo  ============================================================
echo   SevaSetu - Frontend-Only Update (S3 + CloudFront)
echo  ============================================================
echo.

set ENV=dev

REM Get App Runner URL (backend must already be deployed)
echo Fetching backend URL...
for /f "delims=" %%u in ('aws cloudformation describe-stacks --stack-name SevasetuAppRunnerStack-!ENV! --query "Stacks[0].Outputs[?OutputKey==''ServiceUrl''].OutputValue" --output text 2^>^&1') do set BACKEND_URL=%%u

if "!BACKEND_URL!"=="" (
    echo [ERROR] App Runner stack not found. Run deploy.bat first.
    exit /b 1
)
echo Backend URL: !BACKEND_URL!

REM Build frontend
echo.
echo Building frontend...
cd /d "%~dp0dashboard"
set VITE_API_BASE_URL=!BACKEND_URL!
npm run build
if errorlevel 1 (echo [ERROR] Build failed && exit /b 1)
cd /d "%~dp0"

REM Get S3 bucket + CF distribution
for /f "delims=" %%b in ('aws cloudformation describe-stacks --stack-name SevasetuFrontendStack-!ENV! --query "Stacks[0].Outputs[?OutputKey==''FrontendBucketName''].OutputValue" --output text 2^>^&1') do set S3_BUCKET=%%b
for /f "delims=" %%d in ('aws cloudformation describe-stacks --stack-name SevasetuFrontendStack-!ENV! --query "Stacks[0].Outputs[?OutputKey==''DistributionId''].OutputValue" --output text 2^>^&1') do set CF_DIST_ID=%%d
for /f "delims=" %%u in ('aws cloudformation describe-stacks --stack-name SevasetuFrontendStack-!ENV! --query "Stacks[0].Outputs[?OutputKey==''CloudFrontUrl''].OutputValue" --output text 2^>^&1') do set FRONTEND_URL=%%u

echo Uploading to S3: !S3_BUCKET!
aws s3 sync dashboard/dist s3://!S3_BUCKET! --delete --quiet

echo Invalidating CloudFront cache...
aws cloudfront create-invalidation --distribution-id !CF_DIST_ID! --paths "/*" > nul

echo.
echo  Done! Dashboard updated: !FRONTEND_URL!
echo.
pause
