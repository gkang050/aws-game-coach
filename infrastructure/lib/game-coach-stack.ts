import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as apigateway from 'aws-cdk-lib/aws-apigateway';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as cloudfront from 'aws-cdk-lib/aws-cloudfront';
import * as origins from 'aws-cdk-lib/aws-cloudfront-origins';
import * as s3deploy from 'aws-cdk-lib/aws-s3-deployment';
import * as bedrock from 'aws-cdk-lib/aws-bedrock';
import { Construct } from 'constructs';
import * as path from 'path';

export class GameCoachStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // S3 Bucket for video/audio storage
    const mediaBucket = new s3.Bucket(this, 'GameCoachMediaBucket', {
      bucketName: `game-coach-media-${this.account}`,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
      autoDeleteObjects: true,
      cors: [
        {
          allowedMethods: [
            s3.HttpMethods.GET,
            s3.HttpMethods.PUT,
            s3.HttpMethods.POST,
          ],
          allowedOrigins: ['*'],
          allowedHeaders: ['*'],
        },
      ],
    });

    // S3 Bucket for frontend hosting
    const websiteBucket = new s3.Bucket(this, 'GameCoachWebsiteBucket', {
      bucketName: `game-coach-website-${this.account}`,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
      autoDeleteObjects: true,
      websiteIndexDocument: 'index.html',
      websiteErrorDocument: 'index.html',
      publicReadAccess: true,
      blockPublicAccess: {
        blockPublicAcls: false,
        blockPublicPolicy: false,
        ignorePublicAcls: false,
        restrictPublicBuckets: false,
      },
    });

    // Lambda function for video analysis
    // Note: FFmpeg will be installed via Lambda container image or we'll use a simpler approach
    const analysisFunction = new lambda.Function(this, 'AnalysisFunction', {
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'lambda_function.lambda_handler',
      code: lambda.Code.fromAsset(path.join(__dirname, '../../backend')),
      timeout: cdk.Duration.minutes(10),
      memorySize: 10240, // 10GB for large video processing
      environment: {
        BUCKET_NAME: mediaBucket.bucketName,
      },
      // FFmpeg layer removed - will use alternative video processing
    });

    // Add Lambda Function URL for large payload support (up to 6MB response)
    const functionUrl = analysisFunction.addFunctionUrl({
      authType: lambda.FunctionUrlAuthType.NONE,
      cors: {
        allowedOrigins: ['*'],
        allowedMethods: [lambda.HttpMethod.ALL],
        allowedHeaders: ['*'],
        maxAge: cdk.Duration.seconds(300),
      },
    });

    // Grant permissions to Lambda
    mediaBucket.grantReadWrite(analysisFunction);

    // Add Rekognition permissions (including video analysis)
    analysisFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          'rekognition:DetectLabels',
          'rekognition:DetectText',
          'rekognition:DetectFaces',
          'rekognition:StartLabelDetection',
          'rekognition:GetLabelDetection',
        ],
        resources: ['*'],
      })
    );

    // Add Transcribe permissions
    analysisFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          'transcribe:StartTranscriptionJob',
          'transcribe:GetTranscriptionJob',
          'transcribe:DeleteTranscriptionJob',
        ],
        resources: ['*'],
      })
    );

    // Add Bedrock permissions (Amazon Nova + Claude models)
    analysisFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          'bedrock:InvokeModel',
          'bedrock:InvokeModelWithResponseStream',
        ],
        resources: ['*'], // Bedrock models require wildcard
      })
    );

    // Add AWS Marketplace permissions for Claude models
    analysisFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          'aws-marketplace:ViewSubscriptions',
          'aws-marketplace:Subscribe',
        ],
        resources: ['*'],
      })
    );

    // Add Comprehend permissions (for sentiment, entity, and key phrase analysis)
    analysisFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          'comprehend:DetectSentiment',
          'comprehend:DetectEntities',
          'comprehend:DetectKeyPhrases',
          'comprehend:DetectDominantLanguage',
        ],
        resources: ['*'],
      })
    );

    // API Gateway
    const api = new apigateway.RestApi(this, 'GameCoachApi', {
      restApiName: 'Game Coach API',
      description: 'API for GenAI Game Coach',
      binaryMediaTypes: ['*/*'],
    });

    // API Gateway integration
    const analyzeIntegration = new apigateway.LambdaIntegration(analysisFunction, {
      proxy: true,
      allowTestInvoke: true,
    });

    // Analyze endpoint
    const analyze = api.root.addResource('analyze', {
      defaultCorsPreflightOptions: {
        allowOrigins: apigateway.Cors.ALL_ORIGINS,
        allowMethods: apigateway.Cors.ALL_METHODS,
        allowHeaders: ['Content-Type', 'X-Amz-Date', 'Authorization', 'X-Api-Key', 'X-Amz-Security-Token'],
      },
    });
    analyze.addMethod('POST', analyzeIntegration);
    
    // Get upload URL endpoint
    const getUploadUrl = api.root.addResource('get-upload-url');
    getUploadUrl.addMethod('GET', analyzeIntegration); // GET doesn't trigger CORS preflight
    getUploadUrl.addMethod('POST', analyzeIntegration);

    // CloudFront distribution for frontend
    const distribution = new cloudfront.Distribution(this, 'GameCoachDistribution', {
      defaultBehavior: {
        origin: new origins.S3Origin(websiteBucket),
        viewerProtocolPolicy: cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
        cachePolicy: cloudfront.CachePolicy.CACHING_OPTIMIZED,
      },
      defaultRootObject: 'index.html',
      errorResponses: [
        {
          httpStatus: 404,
          responseHttpStatus: 200,
          responsePagePath: '/index.html',
        },
      ],
    });

    // Outputs
    new cdk.CfnOutput(this, 'ApiUrl', {
      value: api.url,
      description: 'API Gateway URL',
      exportName: 'GameCoachApiUrl',
    });

    new cdk.CfnOutput(this, 'WebsiteUrl', {
      value: `https://${distribution.distributionDomainName}`,
      description: 'CloudFront Website URL',
      exportName: 'GameCoachWebsiteUrl',
    });

    new cdk.CfnOutput(this, 'MediaBucketName', {
      value: mediaBucket.bucketName,
      description: 'S3 Bucket for media files',
      exportName: 'GameCoachMediaBucket',
    });

    new cdk.CfnOutput(this, 'WebsiteBucketName', {
      value: websiteBucket.bucketName,
      description: 'S3 Bucket for website files',
      exportName: 'GameCoachWebsiteBucket',
    });

    new cdk.CfnOutput(this, 'FunctionUrl', {
      value: functionUrl.url,
      description: 'Lambda Function URL (for large uploads)',
    });

    // ========================================
    // Bedrock Agent for Interactive Coaching
    // ========================================

    // Lambda function for agent actions
    const agentActionFunction = new lambda.Function(this, 'AgentActionFunction', {
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'agent_action.lambda_handler',
      code: lambda.Code.fromAsset(path.join(__dirname, '../../backend')),
      timeout: cdk.Duration.minutes(10),
      memorySize: 3008,
      environment: {
        BUCKET_NAME: mediaBucket.bucketName,
      },
    });

    // Grant permissions to agent action function
    mediaBucket.grantReadWrite(agentActionFunction);
    
    // Add Bedrock permissions for agent action
    agentActionFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: ['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream'],
        resources: [
          `arn:aws:bedrock:${this.region}:${this.account}:inference-profile/us.amazon.nova-pro-v1:0`,
          `arn:aws:bedrock:${this.region}:${this.account}:inference-profile/us.amazon.nova-lite-v1:0`,
          `arn:aws:bedrock:${this.region}::foundation-model/amazon.nova-*`,
          `arn:aws:bedrock:${this.region}::foundation-model/anthropic.claude-*`,
        ],
      })
    );

    // Add Rekognition permissions (including video analysis)
    agentActionFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          'rekognition:DetectLabels',
          'rekognition:DetectText',
          'rekognition:DetectFaces',
          'rekognition:StartLabelDetection',
          'rekognition:GetLabelDetection',
        ],
        resources: ['*'],
      })
    );

    // Add Transcribe permissions
    agentActionFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          'transcribe:StartTranscriptionJob',
          'transcribe:GetTranscriptionJob',
          'transcribe:DeleteTranscriptionJob',
        ],
        resources: ['*'],
      })
    );

    // Add Comprehend permissions
    agentActionFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          'comprehend:DetectSentiment',
          'comprehend:DetectEntities',
          'comprehend:DetectKeyPhrases',
          'comprehend:DetectDominantLanguage',
        ],
        resources: ['*'],
      })
    );

    // IAM role for Bedrock Agent
    const agentRole = new iam.Role(this, 'BedrockAgentRole', {
      assumedBy: new iam.ServicePrincipal('bedrock.amazonaws.com'),
      description: 'Role for Game Coach Bedrock Agent',
    });

    // Grant agent permission to invoke the action Lambda
    agentActionFunction.grantInvoke(agentRole);

    // Grant agent permission to use foundation models
    agentRole.addToPolicy(
      new iam.PolicyStatement({
        actions: [
          'bedrock:InvokeModel',
          'bedrock:InvokeModelWithResponseStream',
          'bedrock:GetFoundationModel',
          'bedrock:ListFoundationModels',
        ],
        resources: ['*'], // Bedrock foundation models require wildcard
      })
    );

    // Note: Bedrock Agent creation via CDK L2 constructs is limited
    // We'll use CloudFormation (L1) constructs
    // For now, we'll output the necessary information to create the agent manually
    // or use the AWS CLI/Console

    new cdk.CfnOutput(this, 'AgentActionFunctionArn', {
      value: agentActionFunction.functionArn,
      description: 'ARN of the Agent Action Lambda Function',
    });

    new cdk.CfnOutput(this, 'AgentRoleArn', {
      value: agentRole.roleArn,
      description: 'ARN of the Bedrock Agent Role',
    });

    // ========================================
    // Chat Handler for Agent Invocation
    // ========================================

    // Lambda function for chat/agent invocation
    const chatHandlerFunction = new lambda.Function(this, 'ChatHandlerFunction', {
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'chat_handler.lambda_handler',
      code: lambda.Code.fromAsset(path.join(__dirname, '../../backend')),
      timeout: cdk.Duration.minutes(3),
      memorySize: 512,
      environment: {
        AGENT_ID: 'BCQXRI2MRX',
        AGENT_ALIAS_ID: 'DRANIZX6MA',
      },
    });

    // Grant permission to invoke Bedrock Agent
    chatHandlerFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: ['bedrock:InvokeAgent', 'bedrock:InvokeAgentWithResponseStream'],
        resources: [
          `arn:aws:bedrock:${this.region}:${this.account}:agent/BCQXRI2MRX`,
          `arn:aws:bedrock:${this.region}:${this.account}:agent-alias/BCQXRI2MRX/DRANIZX6MA`,
          '*', // Temporary wildcard for debugging
        ],
      })
    );

    // Add API Gateway endpoint for chat
    const chatResource = api.root.addResource('chat', {
      defaultCorsPreflightOptions: {
        allowOrigins: apigateway.Cors.ALL_ORIGINS,
        allowMethods: apigateway.Cors.ALL_METHODS,
        allowHeaders: ['Content-Type', 'X-Amz-Date', 'Authorization', 'X-Api-Key', 'X-Amz-Security-Token'],
      },
    });
    chatResource.addMethod('POST', new apigateway.LambdaIntegration(chatHandlerFunction));

    new cdk.CfnOutput(this, 'ChatEndpoint', {
      value: `${api.url}chat`,
      description: 'Chat endpoint for Bedrock Agent',
    });
  }
}

