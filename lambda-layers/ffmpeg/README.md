# FFmpeg Lambda Layer

This directory should contain the FFmpeg binaries for AWS Lambda.

## Setup

You can either:

1. **Use a pre-built layer** (Recommended):
   - Use the public FFmpeg layer ARN for your region
   - Update the CDK stack to reference the public layer

2. **Build your own**:
   ```bash
   # Download pre-compiled FFmpeg for Lambda
   mkdir -p bin
   cd bin
   wget https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz
   tar xf ffmpeg-release-amd64-static.tar.xz
   mv ffmpeg-*-amd64-static/ffmpeg .
   mv ffmpeg-*-amd64-static/ffprobe .
   chmod +x ffmpeg ffprobe
   cd ..
   ```

## Alternative: Use Serverless FFmpeg Layer

Instead of building your own, you can use a public layer:
- https://github.com/serverlesspub/ffmpeg-aws-lambda-layer

Update the CDK stack to use:
```typescript
const ffmpegLayer = lambda.LayerVersion.fromLayerVersionArn(
  this,
  'FfmpegLayer',
  'arn:aws:lambda:us-east-1:145266761615:layer:ffmpeg:4'
);
```

