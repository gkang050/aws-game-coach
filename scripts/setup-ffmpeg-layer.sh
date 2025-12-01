#!/bin/bash

# Script to setup FFmpeg Lambda Layer

set -e

echo "Setting up FFmpeg Lambda Layer..."

LAYER_DIR="lambda-layers/ffmpeg"
mkdir -p "$LAYER_DIR/bin"

cd "$LAYER_DIR/bin"

# Download FFmpeg static build
echo "Downloading FFmpeg static build..."
wget -q https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz

# Extract
echo "Extracting..."
tar xf ffmpeg-release-amd64-static.tar.xz

# Move binaries
mv ffmpeg-*-amd64-static/ffmpeg .
mv ffmpeg-*-amd64-static/ffprobe .

# Cleanup
rm -rf ffmpeg-*-amd64-static*

# Make executable
chmod +x ffmpeg ffprobe

echo "FFmpeg layer setup complete!"
echo "Binaries located at: $LAYER_DIR/bin/"

