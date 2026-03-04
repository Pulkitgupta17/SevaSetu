@echo off
echo ========================================
echo Starting SevaSetu Backend API Server
echo ========================================
echo.

cd backend

echo Installing dependencies...
pip install -r requirements.txt

echo.
echo Setting up AWS resources (DynamoDB tables, S3 audio bucket)...
python setup_resources.py

echo.
echo Starting server at http://localhost:8000
echo API docs at http://localhost:8000/docs
echo.

python main.py

pause
