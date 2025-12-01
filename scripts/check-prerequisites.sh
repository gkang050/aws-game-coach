#!/bin/bash

# Script to check all prerequisites before deployment

echo "🔍 GenAI Game Coach - Prerequisites Check"
echo "=========================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Track if all checks pass
ALL_CHECKS_PASSED=true

# Function to check command existence
check_command() {
    if command -v $1 &> /dev/null; then
        echo -e "${GREEN}✓${NC} $2 is installed"
        if [ ! -z "$3" ]; then
            VERSION=$($3)
            echo "  Version: $VERSION"
        fi
        return 0
    else
        echo -e "${RED}✗${NC} $2 is NOT installed"
        echo "  Install: $4"
        ALL_CHECKS_PASSED=false
        return 1
    fi
}

# Check Node.js
echo "Checking Node.js..."
check_command "node" "Node.js" "node --version" "https://nodejs.org/"
echo ""

# Check npm
echo "Checking npm..."
check_command "npm" "npm" "npm --version" "Comes with Node.js"
echo ""

# Check Python
echo "Checking Python..."
check_command "python3" "Python 3" "python3 --version" "https://www.python.org/"
echo ""

# Check pip
echo "Checking pip..."
check_command "pip3" "pip" "pip3 --version" "python3 -m ensurepip"
echo ""

# Check AWS CLI
echo "Checking AWS CLI..."
check_command "aws" "AWS CLI" "aws --version" "https://aws.amazon.com/cli/"
echo ""

# Check AWS credentials
echo "Checking AWS credentials..."
if aws sts get-caller-identity &> /dev/null; then
    echo -e "${GREEN}✓${NC} AWS credentials are configured"
    ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
    REGION=$(aws configure get region)
    echo "  Account ID: $ACCOUNT_ID"
    echo "  Region: ${REGION:-us-east-1 (default)}"
else
    echo -e "${RED}✗${NC} AWS credentials are NOT configured"
    echo "  Run: aws configure"
    ALL_CHECKS_PASSED=false
fi
echo ""

# Check CDK
echo "Checking AWS CDK..."
if command -v cdk &> /dev/null; then
    echo -e "${GREEN}✓${NC} AWS CDK is installed"
    VERSION=$(cdk --version)
    echo "  Version: $VERSION"
else
    echo -e "${YELLOW}⚠${NC} AWS CDK is NOT installed (will be installed during deployment)"
    echo "  Or install now: npm install -g aws-cdk"
fi
echo ""

# Check Bedrock access
echo "Checking Amazon Bedrock access..."
if aws bedrock list-foundation-models --region us-east-1 &> /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Amazon Bedrock is accessible"
    
    # Check if Claude 3 Sonnet is available
    CLAUDE_AVAILABLE=$(aws bedrock list-foundation-models --region us-east-1 --query "modelSummaries[?contains(modelId, 'claude-3-sonnet')].modelId" --output text 2>/dev/null)
    
    if [ ! -z "$CLAUDE_AVAILABLE" ]; then
        echo -e "${GREEN}✓${NC} Claude 3 Sonnet model is available"
    else
        echo -e "${YELLOW}⚠${NC} Claude 3 Sonnet model access needs to be enabled"
        echo "  Go to: AWS Console → Bedrock → Model access"
        echo "  Enable: Claude 3 Sonnet by Anthropic"
    fi
else
    echo -e "${YELLOW}⚠${NC} Cannot verify Bedrock access"
    echo "  Ensure Bedrock is available in your region"
    echo "  Enable Claude 3 Sonnet in AWS Console"
fi
echo ""

# Check disk space
echo "Checking disk space..."
if [[ "$OSTYPE" == "darwin"* ]]; then
    AVAILABLE=$(df -h . | awk 'NR==2 {print $4}')
    echo -e "${GREEN}✓${NC} Available disk space: $AVAILABLE"
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    AVAILABLE=$(df -h . | awk 'NR==2 {print $4}')
    echo -e "${GREEN}✓${NC} Available disk space: $AVAILABLE"
fi
echo ""

# Summary
echo "=========================================="
if [ "$ALL_CHECKS_PASSED" = true ]; then
    echo -e "${GREEN}✓ All prerequisites are met!${NC}"
    echo ""
    echo "You're ready to deploy. Run:"
    echo "  bash scripts/deploy.sh"
else
    echo -e "${RED}✗ Some prerequisites are missing${NC}"
    echo ""
    echo "Please install missing components and run this check again."
fi
echo "=========================================="
echo ""

# Additional recommendations
echo "📝 Additional Recommendations:"
echo ""
echo "1. Enable Bedrock Model Access:"
echo "   - Go to AWS Console → Amazon Bedrock"
echo "   - Click 'Model access' → 'Manage model access'"
echo "   - Enable 'Claude 3 Sonnet' by Anthropic"
echo ""
echo "2. Set up billing alerts:"
echo "   - Go to AWS Console → Billing"
echo "   - Set up cost alerts to monitor spending"
echo ""
echo "3. Review documentation:"
echo "   - QUICKSTART.md - Fast deployment guide"
echo "   - DEPLOYMENT.md - Detailed instructions"
echo "   - FAQ.md - Common questions"
echo ""

exit 0

