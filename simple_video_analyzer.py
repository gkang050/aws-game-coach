#!/usr/bin/env python3
"""
Simplified Video Analyzer using Amazon Bedrock Nova
Supports both direct upload (base64) and S3 URI methods
"""

import boto3
import json
import base64
import os
import sys
import uuid
from datetime import datetime

def upload_to_s3(video_path, bucket_name=None):
    """
    Upload video to S3 and return the S3 URI
    
    Args:
        video_path: Path to the video file
        bucket_name: S3 bucket name (auto-detected if not provided)
    
    Returns:
        S3 URI string
    """
    s3_client = boto3.client('s3', region_name='us-west-2')
    
    # Auto-detect bucket name if not provided
    if not bucket_name:
        # Try to find the game-coach bucket
        try:
            response = s3_client.list_buckets()
            for bucket in response['Buckets']:
                if 'game-coach-media' in bucket['Name']:
                    bucket_name = bucket['Name']
                    break
            
            if not bucket_name:
                raise Exception("Could not find game-coach S3 bucket. Please specify bucket_name.")
        except Exception as e:
            raise Exception(f"Error finding S3 bucket: {str(e)}")
    
    # Generate unique key
    file_extension = os.path.splitext(video_path)[1]
    s3_key = f"uploads/{uuid.uuid4().hex}{file_extension}"
    
    print(f"☁️  Uploading to S3: s3://{bucket_name}/{s3_key}")
    
    # Upload file
    with open(video_path, 'rb') as video_file:
        s3_client.upload_fileobj(
            video_file,
            bucket_name,
            s3_key,
            ExtraArgs={'ContentType': 'video/mp4'}
        )
    
    s3_uri = f"s3://{bucket_name}/{s3_key}"
    print(f"✅ Upload complete: {s3_uri}")
    
    return s3_uri, bucket_name, s3_key


def analyze_video_with_nova(video_path, model_id="us.amazon.nova-pro-v1:0", s3_bucket=None):
    """
    Analyze a video file directly using Amazon Nova via Bedrock
    Automatically chooses between base64 (small files) and S3 URI (large files)
    
    Args:
        video_path: Path to the video file
        model_id: Bedrock model ID (default: Nova Pro)
        s3_bucket: S3 bucket name for large files (auto-detected if not provided)
    
    Returns:
        Analysis results as a dictionary
    """
    
    # Check if file exists
    if not os.path.exists(video_path):
        return {"error": f"Video file not found: {video_path}"}
    
    # Check file size
    file_size_mb = os.path.getsize(video_path) / (1024 * 1024)
    print(f"📹 Video file: {video_path}")
    print(f"📊 File size: {file_size_mb:.2f} MB")
    
    # Check if file is too large even for S3 method
    if file_size_mb > 1024:  # 1GB limit
        return {
            "error": f"Video file is too large ({file_size_mb:.2f} MB). Amazon Nova supports videos up to 1GB via S3.",
            "suggestion": "Please use a shorter video clip or compress the video."
        }
    
    # Initialize Bedrock client with extended timeout for large videos
    print("🔌 Connecting to Amazon Bedrock (us-west-2)...")
    from botocore.config import Config
    config = Config(
        read_timeout=900,  # 15 minutes for large video processing
        connect_timeout=60,
        retries={'max_attempts': 3}
    )
    bedrock_runtime = boto3.client(
        service_name='bedrock-runtime',
        region_name='us-west-2',
        config=config
    )
    
    # Prepare the request for Nova
    print(f"🤖 Using model: {model_id}")
    
    # Decide which method to use
    use_s3 = file_size_mb > 25
    
    if use_s3:
        print(f"📦 File is large ({file_size_mb:.2f} MB), using S3 URI method...")
        try:
            s3_uri, bucket_name, s3_key = upload_to_s3(video_path, s3_bucket)
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to upload to S3: {str(e)}",
                "suggestion": "Make sure AWS credentials are configured and you have S3 permissions."
            }
        
        # Nova API format with S3 URI
        video_source = {
            "video": {
                "format": "mp4",
                "source": {
                    "s3Location": {
                        "uri": s3_uri
                    }
                }
            }
        }
    else:
        print(f"📦 File is small ({file_size_mb:.2f} MB), using direct base64 method...")
        # Read video file
        print("📖 Reading video file...")
        with open(video_path, 'rb') as video_file:
            video_bytes = video_file.read()
        
        # Encode to base64
        print("🔄 Encoding video to base64...")
        video_base64 = base64.b64encode(video_bytes).decode('utf-8')
        
        # Nova API format with base64
        video_source = {
            "video": {
                "format": "mp4",
                "source": {
                    "bytes": video_base64
                }
            }
        }
    
    # Build request body
    request_body = {
        "messages": [
            {
                "role": "user",
                "content": [
                    video_source,
                    {
                        "text": """Analyze this gameplay video and provide detailed coaching insights.

Please provide:
1. **Game Identification**: What game is being played?
2. **Gameplay Overview**: Describe what's happening in the video
3. **Player Performance**: Assess the player's skills and decision-making
4. **Strengths**: What is the player doing well?
5. **Areas for Improvement**: What could be improved?
6. **Specific Tips**: Provide 3-5 actionable coaching tips
7. **Overall Assessment**: Rate the gameplay and provide encouragement

Be specific, constructive, and encouraging in your feedback."""
                    }
                ]
            }
        ],
        "inferenceConfig": {
            "max_new_tokens": 2048,
            "temperature": 0.7,
            "top_p": 0.9
        }
    }
    
    # Invoke the model
    if use_s3:
        print("⏳ Analyzing video with Amazon Nova via S3 URI (this may take 1-2 minutes for large videos)...")
    else:
        print("⏳ Analyzing video with Amazon Nova (this may take 30-60 seconds)...")
    
    try:
        response = bedrock_runtime.invoke_model(
            modelId=model_id,
            contentType='application/json',
            accept='application/json',
            body=json.dumps(request_body)
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        
        # Extract the analysis text
        if 'output' in response_body and 'message' in response_body['output']:
            content = response_body['output']['message']['content']
            if isinstance(content, list) and len(content) > 0:
                analysis_text = content[0].get('text', '')
            else:
                analysis_text = str(content)
        else:
            analysis_text = json.dumps(response_body, indent=2)
        
        print("✅ Analysis complete!\n")
        
        result = {
            "success": True,
            "model": model_id,
            "video_size_mb": file_size_mb,
            "method": "s3_uri" if use_s3 else "base64",
            "analysis": analysis_text,
            "raw_response": response_body
        }
        
        if use_s3:
            result["s3_uri"] = s3_uri
            result["s3_bucket"] = bucket_name
            result["s3_key"] = s3_key
        
        return result
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Error: {error_msg}\n")
        
        return {
            "success": False,
            "error": error_msg,
            "model": model_id,
            "video_size_mb": file_size_mb,
            "method": "s3_uri" if use_s3 else "base64"
        }


def main():
    """Main function"""
    
    print("=" * 70)
    print("🎮 AWS Game Coach - Simplified Video Analyzer")
    print("=" * 70)
    print()
    
    # Get video path from command line or use default
    if len(sys.argv) > 1:
        video_path = sys.argv[1]
    else:
        video_path = "test-video/video.mp4"
    
    # Get model ID from command line or use default
    if len(sys.argv) > 2:
        model_id = sys.argv[2]
    else:
        model_id = "us.amazon.nova-pro-v1:0"
    
    # Analyze the video
    result = analyze_video_with_nova(video_path, model_id)
    
    # Print results
    print("=" * 70)
    print("📋 ANALYSIS RESULTS")
    print("=" * 70)
    print()
    
    if result.get("success"):
        print(result["analysis"])
        print()
        print("-" * 70)
        print(f"Model: {result['model']}")
        print(f"Video Size: {result['video_size_mb']:.2f} MB")
        print(f"Method: {result['method']}")
        if result.get('s3_uri'):
            print(f"S3 URI: {result['s3_uri']}")
        print("-" * 70)
    else:
        print(f"❌ Error: {result.get('error', 'Unknown error')}")
        if 'suggestion' in result:
            print(f"💡 Suggestion: {result['suggestion']}")
    
    print()


if __name__ == "__main__":
    main()

