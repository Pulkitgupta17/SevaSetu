#!/bin/bash

# SevaSetu - Start All Servers Script
# This script starts all MCP servers in separate terminal windows

echo "🚀 Starting SevaSetu MCP Servers..."
echo ""

# Check if Python is installed
if ! command -v python &> /dev/null; then
    echo "❌ Python is not installed. Please install Python 3.10+"
    exit 1
fi

# Function to start a server in a new terminal (Windows)
start_server_windows() {
    local server_name=$1
    local server_path=$2
    
    echo "Starting $server_name..."
    start cmd /k "cd $server_path && python -m src.server"
}

# Function to start a server in a new terminal (Linux/Mac)
start_server_unix() {
    local server_name=$1
    local server_path=$2
    
    echo "Starting $server_name..."
    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal -- bash -c "cd $server_path && python -m src.server; exec bash"
    elif command -v xterm &> /dev/null; then
        xterm -e "cd $server_path && python -m src.server" &
    else
        echo "⚠️  Please start $server_name manually:"
        echo "   cd $server_path && python -m src.server"
    fi
}

# Detect OS
if [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
    # Windows
    echo "Detected Windows OS"
    start_server_windows "Sarthi Registry Server" "mcp-servers/sarthi-registry-server"
    start_server_windows "Sanskriti Liaison Server" "mcp-servers/sanskriti-liaison-server"
    start_server_windows "Lipi-Scan Server" "mcp-servers/lipi-scan-server"
else
    # Linux/Mac
    echo "Detected Unix-like OS"
    start_server_unix "Sarthi Registry Server" "mcp-servers/sarthi-registry-server"
    start_server_unix "Sanskriti Liaison Server" "mcp-servers/sanskriti-liaison-server"
    start_server_unix "Lipi-Scan Server" "mcp-servers/lipi-scan-server"
fi

echo ""
echo "✅ All servers starting..."
echo ""
echo "📝 Server URLs:"
echo "   - Sarthi Registry: http://localhost:8001"
echo "   - Sanskriti Liaison: http://localhost:8002"
echo "   - Lipi-Scan: http://localhost:8000"
echo ""
echo "🌐 To start the dashboard, run:"
echo "   cd dashboard && npm run dev"
echo ""
