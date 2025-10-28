#!/bin/bash

# Multi-Agent Earnings Analyzer - Demo Script
# This script demonstrates your solution

echo "========================================="
echo "Multi-Agent Earnings Analyzer Demo"
echo "========================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed. Please install Docker first."
    exit 1
fi

# Build the Docker image
echo "Step 1: Building Docker image..."
docker build -t earnings-analyzer . || {
    echo "Failed to build Docker image. Please check your Dockerfile."
    exit 1
}
echo "✓ Docker image built successfully"
echo ""

# Stop any existing container
echo "Step 2: Cleaning up any existing containers..."
docker stop earnings-analyzer 2>/dev/null
docker rm earnings-analyzer 2>/dev/null
echo "✓ Cleanup complete"
echo ""

# Run the container
echo "Step 3: Starting the application..."
docker run -d \
    --name earnings-analyzer \
    -p 8000:8000 \
    -v $(pwd)/data:/app/data:ro \
    earnings-analyzer || {
    echo "Failed to start container."
    exit 1
}
echo "✓ Application started"
echo ""

# Wait for the application to be ready
echo "Step 4: Waiting for application to be ready..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "✓ Application is ready!"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "Application failed to start. Check logs with: docker logs earnings-analyzer"
        exit 1
    fi
    sleep 1
done
echo ""

# Display available endpoints
echo "Step 5: Available endpoints:"
echo "  - Health Check: http://localhost:8000/health"
echo "  - API Docs: http://localhost:8000/docs"
echo "  - List Agents: http://localhost:8000/agents"
echo "  - Analyze Report: POST http://localhost:8000/analyze"
echo ""

# Test the health endpoint
echo "Step 6: Testing health endpoint..."
curl -s http://localhost:8000/health | python -m json.tool || {
    echo "Health check failed"
}
echo ""

# Test the analysis endpoint with sample data
echo "Step 7: Analyzing sample earnings report..."
echo "Sending request to analyze earnings report..."
curl -X POST http://localhost:8000/analyze \
    -H "Content-Type: application/json" \
    -d '{"report_path": "/app/data/earnings_report_sample.txt"}' \
    -s | python -m json.tool || {
    echo "Analysis request failed"
}
echo ""

echo "========================================="
echo "Demo Complete!"
echo ""
echo "Your application is running at: http://localhost:8000"
echo "API documentation is available at: http://localhost:8000/docs"
echo ""
echo "To view logs: docker logs earnings-analyzer"
echo "To stop the application: docker stop earnings-analyzer"
echo "========================================="
