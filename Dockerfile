# Use official Python runtime as a parent image
FROM python:3.10-slim

# Set the working directory in the container
WORKDIR /app

# Copy the entire project into the container
COPY . /app/

# Install dependencies for the backend AND all three MCP servers
RUN pip install --no-cache-dir -r backend/requirements.txt
RUN pip install --no-cache-dir -r mcp-servers/lipi-scan-server/requirements.txt
RUN pip install --no-cache-dir -r mcp-servers/sarthi-registry-server/requirements.txt
RUN pip install --no-cache-dir -r mcp-servers/sanskriti-liaison-server/requirements.txt

# ---> BULLETPROOF IMPORT FIX: Physically merge all src folders into the backend <---
RUN mkdir -p /app/backend/src && \
    cp -r /app/mcp-servers/lipi-scan-server/src/. /app/backend/src/ && \
    cp -r /app/mcp-servers/sarthi-registry-server/src/. /app/backend/src/ && \
    cp -r /app/mcp-servers/sanskriti-liaison-server/src/. /app/backend/src/ && \
    touch /app/backend/src/__init__.py

# Expose the port FastAPI runs on
EXPOSE 8000

# Change to backend directory to run the server
WORKDIR /app/backend

# Command to run the application using Uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]