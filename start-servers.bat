@echo off
REM SevaSetu - Start All Servers Script (Windows)
REM This script starts all MCP servers in separate command windows

echo.
echo ========================================
echo   Starting SevaSetu MCP Servers
echo ========================================
echo.

REM Start Sarthi Registry Server
echo Starting Sarthi Registry Server...
start "Sarthi Registry Server" cmd /k "cd mcp-servers\sarthi-registry-server && python -m src.server"
timeout /t 2 /nobreak >nul

REM Start Sanskriti Liaison Server
echo Starting Sanskriti Liaison Server...
start "Sanskriti Liaison Server" cmd /k "cd mcp-servers\sanskriti-liaison-server && python -m src.server"
timeout /t 2 /nobreak >nul

REM Start Lipi-Scan Server
echo Starting Lipi-Scan Server...
start "Lipi-Scan Server" cmd /k "cd mcp-servers\lipi-scan-server && python -m src.server"
timeout /t 2 /nobreak >nul

echo.
echo ========================================
echo   All servers are starting...
echo ========================================
echo.
echo Server URLs:
echo   - Sarthi Registry: http://localhost:8001
echo   - Sanskriti Liaison: http://localhost:8002
echo   - Lipi-Scan: http://localhost:8000
echo.
echo To start the dashboard, run:
echo   cd dashboard
echo   npm run dev
echo.
echo Press any key to exit...
pause >nul
