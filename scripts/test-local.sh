#!/bin/bash

# Local testing script for frontend development

set -e

echo "🎮 GenAI Game Coach - Local Development"
echo "======================================="

# Check if frontend dependencies are installed
if [ ! -d "frontend/node_modules" ]; then
    echo "Installing frontend dependencies..."
    cd frontend
    npm install
    cd ..
fi

# Create mock .env for local development
if [ ! -f "frontend/.env" ]; then
    echo "Creating mock .env file..."
    cat > frontend/.env << EOF
VITE_API_URL=http://localhost:8000
EOF
fi

echo ""
echo "Starting frontend development server..."
echo "Open http://localhost:3000 in your browser"
echo ""
echo "Note: For full functionality, you need to deploy the backend to AWS"
echo "Run 'bash scripts/deploy.sh' to deploy the complete application"
echo ""

cd frontend
npm run dev

