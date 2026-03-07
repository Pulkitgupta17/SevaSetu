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
aws cloudformation describe-stacks --stack-name SevasetuAppRunnerStack-!ENV! --query "Stacks[0].Outputs[?OutputKey=='ServiceUrl'].OutputValue" --output text > "%TEMP%\sevasetu_backend_url.txt" 2>nul
set /p BACKEND_URL=<"%TEMP%\sevasetu_backend_url.txt"
del "%TEMP%\sevasetu_backend_url.txt" 2>nul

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
call npm run build
if errorlevel 1 (echo [ERROR] Build failed && exit /b 1)
cd /d "%~dp0"

REM Get S3 bucket + CF distribution
aws cloudformation describe-stacks --stack-name SevasetuFrontendStack-!ENV! --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" --output text > "%TEMP%\sevasetu_bucket.txt" 2>nul
set /p S3_BUCKET=<"%TEMP%\sevasetu_bucket.txt"
del "%TEMP%\sevasetu_bucket.txt" 2>nul

aws cloudformation describe-stacks --stack-name SevasetuFrontendStack-!ENV! --query "Stacks[0].Outputs[?OutputKey=='DistributionId'].OutputValue" --output text > "%TEMP%\sevasetu_cf_id.txt" 2>nul
set /p CF_DIST_ID=<"%TEMP%\sevasetu_cf_id.txt"
del "%TEMP%\sevasetu_cf_id.txt" 2>nul

aws cloudformation describe-stacks --stack-name SevasetuFrontendStack-!ENV! --query "Stacks[0].Outputs[?OutputKey=='CloudFrontUrl'].OutputValue" --output text > "%TEMP%\sevasetu_cf_url.txt" 2>nul
set /p FRONTEND_URL=<"%TEMP%\sevasetu_cf_url.txt"
del "%TEMP%\sevasetu_cf_url.txt" 2>nul

echo Uploading to S3: !S3_BUCKET!
aws s3 sync dashboard/dist s3://!S3_BUCKET! --delete

echo Invalidating CloudFront cache...
aws cloudfront create-invalidation --distribution-id !CF_DIST_ID! --paths "/*" > nul

echo.
echo  Done! Dashboard updated: !FRONTEND_URL!
echo.
pause
