@echo off
REM SevaSetu — One-click local development startup
REM Starts the real FastAPI backend (real AWS services) + instructions for dashboard

echo.
echo ============================================================
echo   SevaSetu Local Development — Real AWS Services
echo ============================================================
echo.

REM ── 1. Install Python dependencies ──────────────────────────
echo [1/3] Installing Python backend dependencies...
cd backend
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: pip install failed. Make sure Python and pip are in PATH.
    pause
    exit /b 1
)

REM ── 2. Set up AWS resources (idempotent) ────────────────────
echo [2/3] Creating DynamoDB tables, S3 bucket, and seeding PM-JAY benefits (if not exist)...
python setup_resources.py
if errorlevel 1 (
    echo WARNING: Resource setup encountered errors. Check AWS credentials.
)

REM ── 3. Start backend in a new window ────────────────────────
echo [3/3] Starting FastAPI backend on http://localhost:8000 ...
start "SevaSetu Backend" cmd /k "python main.py"

cd ..

echo.
echo ============================================================
echo   Backend started! Now start the dashboard separately:
echo.
echo     cd dashboard
echo     npm install
echo     npm run dev
echo.
echo   Then open: http://localhost:3000
echo.
echo   API docs: http://localhost:8000/docs
echo   Health:   http://localhost:8000/health
echo ============================================================
echo.

pause
