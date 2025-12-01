# 🎮 GenAI Game Coach

> AI-powered gameplay analysis and coaching using AWS services

An intelligent game coaching system that analyzes gameplay videos and provides personalized feedback using Amazon Bedrock (Nova Pro), with interactive chat powered by Bedrock Agents.

![AWS](https://img.shields.io/badge/AWS-Cloud-orange?logo=amazon-aws)
![Bedrock](https://img.shields.io/badge/Amazon-Bedrock-blue)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python)

## 🌟 Features

- **🎥 Video Analysis**: Native video understanding using Amazon Nova Pro (supports up to 1GB videos)
- **🤖 AI Coaching**: Comprehensive gameplay insights and personalized recommendations
- **💬 Interactive Chat**: Conversational coaching powered by Bedrock Agents with context-aware responses
- **⚡ Smart Upload**: Direct S3 upload with automatic routing for small/large videos
- **🎨 Modern UI**: Clean, responsive React interface with real-time analysis display
- **☁️ Fully Serverless**: Auto-scaling, pay-per-use AWS architecture

## 📋 Prerequisites

Before you begin, ensure you have:

- **AWS Account** with admin access
- **AWS CLI** installed and configured (`aws configure`)
- **Node.js** 18+ (`node --version`)
- **Python** 3.11+ (`python --version`)
- **Git** installed

## 🚀 Quick Start

### Step 1: Enable Amazon Bedrock Models

**This is critical!** Enable the required models in AWS Bedrock:

1. Log in to [AWS Console](https://console.aws.amazon.com/)
2. Navigate to **Amazon Bedrock**
3. Click **Model access** in the left sidebar
4. Click **Manage model access** (orange button)
5. Enable the following models:
   - ✅ **Amazon Nova Pro** (us.amazon.nova-pro-v1:0)
   - ✅ **Claude 3 Haiku** (anthropic.claude-3-haiku-20240307-v1:0)
6. Click **Request model access**
7. Wait for approval (usually instant - status will show "Access granted")

### Step 2: Clone and Deploy

```bash
# Clone the repository
cd aws-game-coach

# Make scripts executable
chmod +x scripts/*.sh

# Check prerequisites
bash scripts/check-prerequisites.sh

# Deploy everything (infrastructure + frontend)
bash scripts/deploy.sh
```

**Deployment time**: 10-15 minutes (first time)

### Step 3: Access Your Application

After deployment completes, you'll see:

```
🎉 Deployment Complete!
========================================
API URL: https://abc123.execute-api.us-west-2.amazonaws.com/prod
Website URL: https://d123abc.cloudfront.net
========================================
```

1. Open the **Website URL** in your browser
2. Upload a gameplay video (15-60 seconds recommended)
3. Click "Analyze Gameplay"
4. Review AI-generated insights
5. Chat with the AI coach for personalized advice!

**Note**: CloudFront may take 10-15 minutes to fully propagate. If you see an error, wait and refresh.

## 🏗️ Architecture

```
┌─────────────┐
│   Browser   │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│   CloudFront    │ ◄── React Frontend
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  API Gateway    │
│  + Lambda URL   │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────┐
│    Lambda Functions (3)         │
│  1. Analysis (video processing) │
│  2. Chat Handler (agent invoke) │
│  3. Agent Action (data fetch)   │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│      AWS AI Services            │
│  • Amazon Nova Pro (video)      │
│  • Bedrock Agent (chat)         │
│  • Claude 3 Haiku (agent LLM)   │
│  • Amazon S3 (storage)          │
└─────────────────────────────────┘
```

### Key Components

1. **Frontend (React + Vite)**
   - Video upload interface
   - 3-section analysis display (Rekognition, Nova, Combined)
   - Interactive chat with AI coach
   - 18 quick action buttons for common questions

2. **Backend (Python Lambda)**
   - **Analysis Function**: Processes videos, invokes Nova Pro
   - **Chat Handler**: Manages Bedrock Agent conversations
   - **Agent Action**: Retrieves video analysis for agent

3. **AI Layer**
   - **Amazon Nova Pro**: Native video understanding (up to 1GB)
   - **Bedrock Agent**: Context-aware conversational AI
   - **Claude 3 Haiku**: Fast, cost-effective agent LLM

4. **Storage**
   - **S3 Media Bucket**: Stores uploaded videos
   - **S3 Website Bucket**: Hosts React frontend

## 📖 How It Works

### Video Analysis Flow

1. **Upload**: User selects video → Frontend requests pre-signed S3 URL → Direct upload to S3
2. **Routing**: Frontend determines endpoint based on video size:
   - Small (<50MB) → API Gateway → Lambda
   - Large (>50MB) → Lambda Function URL (10-min timeout)
3. **Processing**: Lambda checks video size:
   - Small (<25MB) → Download to /tmp, encode as base64
   - Large (>25MB) → Use S3 URI directly (no download needed)
4. **Analysis**: Lambda invokes Amazon Nova Pro with video
5. **Results**: Nova analyzes video (1-5 minutes) and returns insights
6. **Display**: Frontend shows results in 3 sections

### Chat Flow (Bedrock Agent)

1. **User Message**: User types question in chat interface
2. **Context**: Frontend sends message + S3 key + analysis context
3. **Agent Invocation**: Chat Handler Lambda invokes Bedrock Agent
4. **Function Calling**: Agent decides if it needs data:
   - Calls `get_video_analysis(s3_key)` to retrieve analysis
   - Calls `get_gameplay_stats(s3_key)` for metadata
   - Calls `provide_coaching_tip(category)` for specific advice
5. **Response**: Agent generates coaching response using retrieved data
6. **Streaming**: Response streams back to frontend
7. **Context**: Agent maintains conversation history for follow-ups

## 💻 Project Structure

```
aws-game-coach/
├── frontend/                    # React application
│   ├── src/
│   │   ├── App.tsx             # Main app component
│   │   ├── Chat.tsx            # Chat interface
│   │   └── *.css               # Styles
│   └── package.json
├── backend/                     # Lambda functions
│   ├── lambda_function.py      # Video analysis handler
│   ├── chat_handler.py         # Bedrock Agent invocation
│   ├── agent_action.py         # Agent action group functions
│   └── requirements.txt
├── infrastructure/              # AWS CDK (TypeScript)
│   ├── lib/
│   │   └── game-coach-stack.ts # Infrastructure definition
│   └── package.json
├── scripts/                     # Automation scripts
│   ├── deploy.sh               # One-command deployment
│   ├── check-prerequisites.sh  # Prerequisites checker
│   └── test-with-video.sh      # Testing script
└── README.md                    # This file
```

## 🧪 Testing

### Test with Sample Video

```bash
# Test with a video from test-video folder
bash scripts/test-with-video.sh test-video/video-short.mp4
```

### Test via Web Interface

1. Access the CloudFront URL
2. Upload a gameplay video:
   - **Duration**: 15-60 seconds (recommended)
   - **Format**: MP4, MOV, AVI
   - **Size**: Up to 1GB (larger = longer processing)
   - **Quality**: 720p or higher for best results
3. Click "Analyze Gameplay"
4. Wait for analysis (10 seconds - 5 minutes depending on size)
5. Review results and chat with the AI coach

### Creating Test Videos

Don't have a gameplay video? Create one with FFmpeg:

```bash
# Create a 30-second test video
ffmpeg -f lavfi -i testsrc=duration=30:size=1280x720:rate=30 \
  -f lavfi -i sine=frequency=1000:duration=30 \
  -pix_fmt yuv420p test-video/test.mp4
```

## 🛠️ Configuration

### Environment Variables

**Frontend (.env)**
```
VITE_API_URL=https://your-api-gateway-url.execute-api.us-west-2.amazonaws.com/prod
```

**Backend (Lambda)**
- `BUCKET_NAME`: Automatically set by CDK
- `AGENT_ID`: Bedrock Agent ID (set in CDK)
- `AGENT_ALIAS_ID`: Bedrock Agent Alias ID (set in CDK)

### AWS Region

Default region is `us-west-2` (Oregon). To change:

1. Edit `infrastructure/bin/infrastructure.ts`:
```typescript
region: 'us-east-1', // Change to your preferred region
```

2. Ensure Bedrock models are available in your chosen region
3. Redeploy: `cd infrastructure && cdk deploy`

## 🐛 Troubleshooting

### Issue: "Bedrock Access Denied"

**Solution**:
1. Go to AWS Console → Bedrock → Model access
2. Verify both Nova Pro and Claude 3 Haiku are enabled
3. Check IAM permissions include `bedrock:InvokeModel`
4. Redeploy: `cd infrastructure && cdk deploy`

### Issue: "Lambda Timeout"

**Solution**:
- Use shorter videos (< 60 seconds)
- Check CloudWatch logs: `aws logs tail /aws/lambda/GameCoachStack-AnalysisFunction --follow`
- For large videos, use the Lambda Function URL endpoint (automatically handled by frontend)

### Issue: "CloudFront 403 Error"

**Solution**:
- Wait 10-15 minutes for CloudFront propagation
- Clear browser cache
- Verify S3 bucket has public read access
- Invalidate CloudFront cache:
```bash
aws cloudfront create-invalidation \
  --distribution-id YOUR_DIST_ID \
  --paths "/*"
```

### Issue: "No Chat Response"

**Solution**:
1. Verify Bedrock Agent is created and active
2. Check agent has correct IAM permissions
3. Ensure Claude 3 Haiku is enabled in Bedrock
4. Review CloudWatch logs for Chat Handler Lambda

### View Logs

```bash
# Analysis Lambda logs
aws logs tail /aws/lambda/GameCoachStack-AnalysisFunction --follow

# Chat Handler logs
aws logs tail /aws/lambda/GameCoachStack-ChatHandler --follow

# Agent Action logs
aws logs tail /aws/lambda/GameCoachStack-AgentAction --follow
```

## 💰 Cost Estimation

### Per Video Analysis
- **Small video (10MB, 30 sec)**: ~$0.05
- **Medium video (100MB, 2 min)**: ~$0.15
- **Large video (500MB, 5 min)**: ~$0.30

### Per Chat Message
- **Simple question**: ~$0.001
- **With function calling**: ~$0.003

### Monthly Estimates (100 videos + 500 chat messages)
| Service | Cost |
|---------|------|
| Lambda | $5-10 |
| Bedrock Nova Pro | $15-25 |
| Bedrock Agent (Haiku) | $2-5 |
| S3 Storage | $2-3 |
| CloudFront | $1-2 |
| API Gateway | $1-2 |
| **Total** | **~$26-47** |

### Cost Optimization Tips
1. Use shorter videos (30s instead of 60s)
2. Delete old videos with S3 lifecycle policies
3. Implement caching for repeated analyses
4. Set CloudWatch log retention to 7 days

## 🔒 Security

### Current Setup (PoC)
- ✅ Lambda IAM roles with least privilege
- ✅ S3 pre-signed URLs (10-minute expiration)
- ✅ CORS enabled for cross-origin requests
- ⚠️ No authentication (public access)

### Production Recommendations
1. **Add Authentication**
   - AWS Cognito for user management
   - API Gateway API keys
   - JWT tokens for API access

2. **Enhance Security**
   - Enable S3 bucket encryption
   - Implement AWS WAF for DDoS protection
   - Use VPC for Lambda functions
   - Enable CloudTrail for audit logging

3. **Add Monitoring**
   - CloudWatch alarms for errors
   - Cost alerts
   - Performance metrics dashboard

## 🗑️ Cleanup

To remove all AWS resources and stop billing:

```bash
cd infrastructure
cdk destroy
```

This will delete:
- ✅ Lambda functions (3)
- ✅ API Gateway
- ✅ S3 buckets (and all contents)
- ✅ CloudFront distribution
- ✅ IAM roles and policies

**Note**: CloudWatch logs and Bedrock model access remain (minimal cost).

## 🚧 Future Enhancements

- [ ] User authentication (Cognito)
- [ ] Analysis history (DynamoDB)
- [ ] Real-time streaming analysis
- [ ] Multi-game support with game-specific models
- [ ] Voice feedback (Amazon Polly)
- [ ] Video comparison (compare multiple sessions)
- [ ] Export reports (PDF/JSON)
- [ ] Leaderboards and community features

## 🎯 Key Technical Decisions

1. **Amazon Nova Pro**: Native video understanding, no frame extraction needed
2. **Bedrock Agent**: Context-aware chat with function calling
3. **Direct S3 Upload**: Bypasses API Gateway payload limits
4. **Dual Endpoint Strategy**: API Gateway for small videos, Lambda URL for large
5. **S3 URI for Large Videos**: No download needed, supports up to 1GB
6. **Claude 3 Haiku for Agent**: Fast, cost-effective, supports tool use

## 📚 Technology Stack

### Frontend
- React 18 with TypeScript
- Vite (build tool)
- Axios (HTTP client)
- Lucide React (icons)

### Backend
- Python 3.11 (Lambda runtime)
- Boto3 (AWS SDK)
- Bedrock Runtime API

### Infrastructure
- AWS CDK (TypeScript)
- Amazon Bedrock (Nova Pro, Agents, Claude 3 Haiku)
- AWS Lambda (serverless compute)
- Amazon S3 (object storage)
- API Gateway (REST API)
- CloudFront (CDN)

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with AWS AI services
- Powered by Amazon Nova Pro and Claude 3 Haiku
- UI inspired by modern gaming interfaces

---

**Built with ❤️ using AWS and GenAI**

*Note: This is a proof-of-concept. For production use, implement additional security, monitoring, and error handling.*
