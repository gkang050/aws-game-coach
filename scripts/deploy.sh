#!/bin/bash

# Deployment script for GenAI Game Coach

set -e

echo "🎮 GenAI Game Coach - Deployment Script"
echo "========================================"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if AWS CLI is configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}Error: AWS CLI is not configured. Please run 'aws configure' first.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ AWS CLI configured${NC}"

# Check if CDK is installed
if ! command -v cdk &> /dev/null; then
    echo -e "${YELLOW}CDK not found. Installing...${NC}"
    npm install -g aws-cdk
fi

echo -e "${GREEN}✓ CDK installed${NC}"

# Install infrastructure dependencies
echo -e "${YELLOW}Installing infrastructure dependencies...${NC}"
cd infrastructure
npm install
cd ..

echo -e "${GREEN}✓ Infrastructure dependencies installed${NC}"

# Setup FFmpeg layer (optional - can use public layer instead)
echo -e "${YELLOW}Setting up FFmpeg layer...${NC}"
if [ ! -f "lambda-layers/ffmpeg/bin/ffmpeg" ]; then
    echo -e "${YELLOW}FFmpeg not found. You can either:${NC}"
    echo "1. Run: bash scripts/setup-ffmpeg-layer.sh"
    echo "2. Or update the CDK stack to use a public FFmpeg layer"
    echo ""
    read -p "Do you want to use a public FFmpeg layer? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${YELLOW}Please update infrastructure/lib/game-coach-stack.ts to use public layer${NC}"
        echo "Replace the ffmpegLayer definition with:"
        echo "const ffmpegLayer = lambda.LayerVersion.fromLayerVersionArn("
        echo "  this, 'FfmpegLayer',"
        echo "  'arn:aws:lambda:us-east-1:145266761615:layer:ffmpeg:4'"
        echo ");"
    fi
fi

# Bootstrap CDK (if needed)
echo -e "${YELLOW}Bootstrapping CDK...${NC}"
cd infrastructure
cdk bootstrap || echo "CDK already bootstrapped"

# Deploy infrastructure
echo -e "${YELLOW}Deploying infrastructure...${NC}"
cdk deploy --require-approval never

# Get outputs
API_URL=$(aws cloudformation describe-stacks --stack-name GameCoachStack --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" --output text)
WEBSITE_BUCKET=$(aws cloudformation describe-stacks --stack-name GameCoachStack --query "Stacks[0].Outputs[?OutputKey=='WebsiteBucketName'].OutputValue" --output text)
CLOUDFRONT_URL=$(aws cloudformation describe-stacks --stack-name GameCoachStack --query "Stacks[0].Outputs[?OutputKey=='WebsiteUrl'].OutputValue" --output text)

cd ..

echo -e "${GREEN}✓ Infrastructure deployed${NC}"

# Build frontend
echo -e "${YELLOW}Building frontend...${NC}"
cd frontend

# Create .env file with API URL
cat > .env << EOF
VITE_API_URL=${API_URL}
EOF

npm install
npm run build

echo -e "${GREEN}✓ Frontend built${NC}"

# Deploy frontend to S3
echo -e "${YELLOW}Deploying frontend to S3...${NC}"
aws s3 sync dist/ s3://${WEBSITE_BUCKET}/ --delete

echo -e "${GREEN}✓ Frontend deployed${NC}"

cd ..

# Print success message
echo ""
echo -e "${GREEN}========================================"
echo "🎉 Deployment Complete!"
echo "========================================${NC}"
echo ""
echo -e "${GREEN}API URL:${NC} $API_URL"
echo -e "${GREEN}Website URL:${NC} $CLOUDFRONT_URL"
echo ""
echo -e "${YELLOW}Note: CloudFront distribution may take 10-15 minutes to fully propagate.${NC}"
echo ""
echo "Next steps:"
echo "1. Visit the website URL above"
echo "2. Upload a gameplay video (15-60 seconds recommended)"
echo "3. Get AI-powered coaching feedback!"
echo ""

