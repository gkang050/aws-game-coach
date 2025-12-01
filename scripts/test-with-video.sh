#!/bin/bash

# Script to test the GenAI Game Coach with a specific video file

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🎮 GenAI Game Coach - Video Test Script${NC}"
echo "========================================"
echo ""

# Check if video file is provided
if [ -z "$1" ]; then
    echo -e "${RED}Error: No video file specified${NC}"
    echo ""
    echo "Usage: bash scripts/test-with-video.sh <video-file> [coaching-style]"
    echo ""
    echo "Examples:"
    echo "  bash scripts/test-with-video.sh test-videos/gameplay.mp4"
    echo "  bash scripts/test-with-video.sh test-videos/gameplay.mp4 analyst"
    echo ""
    echo "Available coaching styles: coach, analyst, encourager"
    echo ""
    exit 1
fi

VIDEO_FILE="$1"
COACHING_STYLE="${2:-coach}"

# Check if video file exists
if [ ! -f "$VIDEO_FILE" ]; then
    echo -e "${RED}Error: Video file not found: $VIDEO_FILE${NC}"
    echo ""
    echo "Available videos in test-videos/:"
    ls -lh test-videos/ 2>/dev/null || echo "  (test-videos folder not found)"
    echo ""
    exit 1
fi

# Get video info
FILE_SIZE=$(du -h "$VIDEO_FILE" | cut -f1)
echo -e "${GREEN}✓${NC} Video file found: $VIDEO_FILE"
echo "  Size: $FILE_SIZE"
echo ""

# Check if API URL is available
if [ -z "$API_URL" ]; then
    echo -e "${YELLOW}⚠${NC} API_URL not set. Attempting to get from CloudFormation..."
    API_URL=$(aws cloudformation describe-stacks --stack-name GameCoachStack --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" --output text 2>/dev/null)
    
    if [ -z "$API_URL" ]; then
        echo -e "${RED}Error: Could not find API URL${NC}"
        echo ""
        echo "Please either:"
        echo "1. Deploy the application first: bash scripts/deploy.sh"
        echo "2. Or set API_URL environment variable:"
        echo "   export API_URL=https://your-api-gateway-url/prod"
        echo ""
        exit 1
    fi
fi

echo -e "${GREEN}✓${NC} API URL: $API_URL"
echo -e "${GREEN}✓${NC} Coaching style: $COACHING_STYLE"
echo ""

# Confirm before proceeding
echo -e "${YELLOW}Ready to analyze video. This will:${NC}"
echo "  1. Upload video to API Gateway"
echo "  2. Process with Lambda (15-30 seconds)"
echo "  3. Return AI coaching insights"
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Cancelled."
    exit 0
fi

# Upload and analyze
echo ""
echo -e "${BLUE}📤 Uploading video...${NC}"
echo ""

START_TIME=$(date +%s)

# Make API request
RESPONSE=$(curl -s -X POST "${API_URL}analyze" \
  -H "Content-Type: multipart/form-data" \
  -F "video=@${VIDEO_FILE}" \
  -F "coachStyle=${COACHING_STYLE}" \
  -w "\nHTTP_STATUS:%{http_code}")

HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | sed '/HTTP_STATUS/d')

END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))

echo ""
echo "========================================"

# Check response status
if [ "$HTTP_STATUS" = "200" ]; then
    echo -e "${GREEN}✓ Analysis Complete!${NC}"
    echo "  Processing time: ${DURATION}s"
    echo ""
    
    # Parse and display results
    echo -e "${BLUE}📊 Results:${NC}"
    echo ""
    
    # Pretty print JSON
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
    
    echo ""
    echo "========================================"
    echo -e "${GREEN}✓ Test successful!${NC}"
    
    # Save results to file
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    RESULTS_FILE="test-results-${TIMESTAMP}.json"
    echo "$BODY" > "$RESULTS_FILE"
    echo ""
    echo "Results saved to: $RESULTS_FILE"
    
else
    echo -e "${RED}✗ Analysis Failed${NC}"
    echo "  HTTP Status: $HTTP_STATUS"
    echo "  Duration: ${DURATION}s"
    echo ""
    echo -e "${YELLOW}Response:${NC}"
    echo "$BODY"
    echo ""
    echo "========================================"
    echo -e "${RED}✗ Test failed${NC}"
    echo ""
    echo "Troubleshooting:"
    echo "1. Check CloudWatch logs:"
    echo "   aws logs tail /aws/lambda/GameCoachStack-AnalysisFunction --follow"
    echo ""
    echo "2. Verify video format (MP4 recommended)"
    echo ""
    echo "3. Check video size (< 50MB)"
    echo ""
    echo "4. Try a different video"
    echo ""
    exit 1
fi

echo ""
echo "Next steps:"
echo "1. Review the coaching insights above"
echo "2. Try different coaching styles: coach, analyst, encourager"
echo "3. Test with different videos from test-videos/"
echo "4. Open the web UI for a better experience:"
echo "   $(aws cloudformation describe-stacks --stack-name GameCoachStack --query "Stacks[0].Outputs[?OutputKey=='WebsiteUrl'].OutputValue" --output text 2>/dev/null)"
echo ""

