#!/bin/bash

# Script to create Bedrock Agent for Game Coach
# This script creates the agent, action group, and alias

set -e

echo "Creating Bedrock Agent for Game Coach..."

# Get outputs from CDK
AGENT_ROLE_ARN=$(aws cloudformation describe-stacks --stack-name GameCoachStack --query 'Stacks[0].Outputs[?OutputKey==`AgentRoleArn`].OutputValue' --output text)
ACTION_FUNCTION_ARN=$(aws cloudformation describe-stacks --stack-name GameCoachStack --query 'Stacks[0].Outputs[?OutputKey==`AgentActionFunctionArn`].OutputValue' --output text)

echo "Agent Role ARN: $AGENT_ROLE_ARN"
echo "Action Function ARN: $ACTION_FUNCTION_ARN"

# Create the Bedrock Agent
echo "Creating Bedrock Agent..."
AGENT_RESPONSE=$(aws bedrock-agent create-agent \
  --agent-name "GameCoachAgent" \
  --agent-resource-role-arn "$AGENT_ROLE_ARN" \
  --foundation-model "anthropic.claude-3-5-sonnet-20241022-v2:0" \
  --instruction "You are an AI Game Coach that helps players improve their gameplay. You can analyze gameplay videos, provide personalized feedback, track player statistics, and suggest training drills. Be encouraging, specific, and actionable in your coaching. When a user uploads a video, use the analyzeGameplay function to analyze it. You can also get player statistics and suggest training drills based on their weaknesses." \
  --description "Interactive AI Game Coach with video analysis capabilities" \
  --idle-session-ttl-in-seconds 600 \
  --region us-west-2)

AGENT_ID=$(echo $AGENT_RESPONSE | jq -r '.agent.agentId')
echo "Agent created with ID: $AGENT_ID"

# Wait a moment for agent to be ready
sleep 5

# Upload the API schema to S3
BUCKET_NAME=$(aws cloudformation describe-stacks --stack-name GameCoachStack --query 'Stacks[0].Outputs[?OutputKey==`MediaBucketName`].OutputValue' --output text)
aws s3 cp ../backend/agent_schema.json s3://$BUCKET_NAME/agent-schema/schema.json

echo "API Schema uploaded to S3"

# Create Action Group
echo "Creating Action Group..."
ACTION_GROUP_RESPONSE=$(aws bedrock-agent create-agent-action-group \
  --agent-id "$AGENT_ID" \
  --agent-version "DRAFT" \
  --action-group-name "GameCoachActions" \
  --action-group-executor "{\"lambda\": \"$ACTION_FUNCTION_ARN\"}" \
  --api-schema "{\"s3\": {\"s3BucketName\": \"$BUCKET_NAME\", \"s3ObjectKey\": \"agent-schema/schema.json\"}}" \
  --description "Actions for analyzing gameplay and providing coaching" \
  --region us-west-2)

ACTION_GROUP_ID=$(echo $ACTION_GROUP_RESPONSE | jq -r '.agentActionGroup.actionGroupId')
echo "Action Group created with ID: $ACTION_GROUP_ID"

# Prepare the agent
echo "Preparing agent..."
aws bedrock-agent prepare-agent \
  --agent-id "$AGENT_ID" \
  --region us-west-2

# Wait for preparation
echo "Waiting for agent preparation..."
sleep 10

# Create agent alias
echo "Creating agent alias..."
ALIAS_RESPONSE=$(aws bedrock-agent create-agent-alias \
  --agent-id "$AGENT_ID" \
  --agent-alias-name "prod" \
  --description "Production alias for Game Coach Agent" \
  --region us-west-2)

ALIAS_ID=$(echo $ALIAS_RESPONSE | jq -r '.agentAlias.agentAliasId')
echo "Agent Alias created with ID: $ALIAS_ID"

# Save agent info
echo "Saving agent information..."
cat > ../backend/agent_info.json << EOF
{
  "agentId": "$AGENT_ID",
  "agentAliasId": "$ALIAS_ID",
  "actionGroupId": "$ACTION_GROUP_ID",
  "region": "us-west-2"
}
EOF

echo ""
echo "✅ Bedrock Agent created successfully!"
echo ""
echo "Agent ID: $AGENT_ID"
echo "Alias ID: $ALIAS_ID"
echo "Action Group ID: $ACTION_GROUP_ID"
echo ""
echo "Agent info saved to backend/agent_info.json"

