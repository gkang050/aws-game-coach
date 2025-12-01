# Test Videos for GenAI Game Coach

This folder contains sample gameplay videos for testing and demo purposes.

## 📁 Recommended Test Videos

### Good Test Video Characteristics

For best demo results, use videos with:
- ✅ **Duration**: 15-60 seconds
- ✅ **Format**: MP4, MOV, or AVI
- ✅ **Resolution**: 720p or 1080p
- ✅ **Size**: Under 50MB
- ✅ **Content**: Clear gameplay action
- ✅ **Audio**: Player commentary or game sounds
- ✅ **Lighting**: Well-lit scenes
- ✅ **UI**: Visible game elements (health, score, etc.)

## 🎮 Video Categories

### 1. FPS/Shooter Games
- Fast-paced action
- Clear aiming and movement
- Combat scenarios
- Good for demonstrating reaction time analysis

### 2. Strategy/MOBA Games
- Decision-making moments
- Team coordination
- Resource management
- Good for demonstrating strategic analysis

### 3. Sports/Racing Games
- Timing and precision
- Competitive scenarios
- Score-based gameplay
- Good for demonstrating performance metrics

### 4. General Gaming
- Any game type works!
- The AI adapts to different genres
- No game-specific integration needed

## 🚀 Using Test Videos

### Option 1: Web Upload (Recommended)

1. Deploy the application: `bash scripts/deploy.sh`
2. Open the Website URL in your browser
3. Drag and drop a video from this folder
4. Select coaching style and analyze!

### Option 2: Quick Test Script

```bash
# Test with a specific video
bash scripts/test-with-video.sh test-videos/your-video.mp4
```

### Option 3: API Direct Test

```bash
# Test API directly with curl
curl -X POST https://your-api-url/prod/analyze \
  -H "Content-Type: multipart/form-data" \
  -F "video=@test-videos/your-video.mp4" \
  -F "coachStyle=coach"
```

## 📊 Expected Results

After analysis, you should see:

### Video Analysis
- Detected objects and scenes
- On-screen text (scores, UI elements)
- Confidence scores for each detection

### Audio Analysis
- Transcribed speech
- Sentiment (Positive/Neutral/Negative)
- Audio quality assessment

### Coaching Insights
- Performance summary
- 3 actionable tips
- Style-specific feedback

## 🎯 Demo Scenarios

### Scenario 1: Quick Demo
**Video**: Any 20-30 second clip  
**Style**: Coach  
**Purpose**: Show basic functionality  
**Time**: 2 minutes

### Scenario 2: Style Comparison
**Video**: Same video, 3 times  
**Styles**: Coach, Analyst, Encourager  
**Purpose**: Show AI personality adaptation  
**Time**: 5 minutes

### Scenario 3: Multi-Game Demo
**Videos**: 3 different game types  
**Style**: Any  
**Purpose**: Show game-agnostic capability  
**Time**: 10 minutes

## 🛠️ Creating Your Own Test Videos

### From Gameplay Recording

```bash
# Record with OBS Studio (free)
# 1. Set output to MP4
# 2. Resolution: 1280x720 or 1920x1080
# 3. Record 30-60 seconds of gameplay
# 4. Save to this folder
```

### From YouTube Clips

```bash
# Install yt-dlp
pip install yt-dlp

# Download a 30-second clip
yt-dlp -f "best[height<=720]" \
  --download-sections "*0:00-0:30" \
  -o "test-videos/%(title)s.%(ext)s" \
  "YOUTUBE_URL"
```

### Generate Test Video (No Gameplay?)

```bash
# Create a synthetic test video
ffmpeg -f lavfi -i testsrc=duration=30:size=1280x720:rate=30 \
  -f lavfi -i sine=frequency=1000:duration=30 \
  -pix_fmt yuv420p test-videos/synthetic-test.mp4

# Create with text overlay
ffmpeg -f lavfi -i testsrc=duration=30:size=1280x720:rate=30 \
  -vf "drawtext=text='GAME DEMO':fontsize=60:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2" \
  -f lavfi -i sine=frequency=1000:duration=30 \
  -pix_fmt yuv420p test-videos/test-with-text.mp4
```

## 📝 Video Naming Convention

Use descriptive names:
```
game-type_duration_description.mp4

Examples:
- fps_30s_combat-scene.mp4
- moba_45s_team-fight.mp4
- racing_20s_overtake.mp4
- sports_30s_goal-scoring.mp4
```

## ✅ Pre-Demo Checklist

Before your demo:
- [ ] Videos are in MP4 format
- [ ] Videos are under 50MB each
- [ ] Videos are 15-60 seconds long
- [ ] Videos have clear audio (if applicable)
- [ ] Videos are tested and working
- [ ] Backup videos prepared
- [ ] Videos copied to demo machine

## 🎬 Demo Tips

### Best Practices
1. **Test videos beforehand** - Don't demo with untested videos
2. **Have backups** - Prepare 2-3 videos in case one fails
3. **Start with shortest** - Use 20-30 second videos for quick demos
4. **Show variety** - Different games show versatility
5. **Explain while processing** - Use the 15-20 second wait time to explain architecture

### What Makes a Good Demo Video
- ✅ Clear action happening
- ✅ Visible UI elements
- ✅ Some player audio/commentary
- ✅ Good lighting/visibility
- ✅ Interesting gameplay moment
- ❌ Avoid: Loading screens, menus, very dark scenes

## 📊 Sample Results

### Example 1: FPS Game (30 seconds)
**Video Analysis**: Weapon, Character, Crosshair, UI Elements  
**Audio**: "Let's push forward" - Positive sentiment  
**Coaching**: "Good aggressive positioning. Work on crosshair placement."

### Example 2: MOBA Game (45 seconds)
**Video Analysis**: Map, Characters, Abilities, Health Bars  
**Audio**: "We need to group up" - Neutral sentiment  
**Coaching**: "Strong team awareness. Consider timing your abilities better."

### Example 3: Racing Game (20 seconds)
**Video Analysis**: Car, Track, Speed, Position  
**Audio**: Engine sounds - Neutral sentiment  
**Coaching**: "Smooth cornering. Practice earlier braking for tighter turns."

## 🔧 Troubleshooting

### Video Won't Upload
- Check file size (< 50MB)
- Verify format (MP4 recommended)
- Try converting: `ffmpeg -i input.mov -c:v libx264 -c:a aac output.mp4`

### Analysis Fails
- Video might be corrupted - try re-encoding
- Check CloudWatch logs for specific errors
- Try a different video to isolate the issue

### Poor Results
- Video might be too dark/unclear
- Audio might be too quiet
- Try a video with clearer gameplay

## 📞 Support

If you have issues with test videos:
1. Check [FAQ.md](../FAQ.md) for common questions
2. Review [DEMO_GUIDE.md](../DEMO_GUIDE.md) for demo tips
3. Check CloudWatch logs for errors
4. Try the synthetic test video first

---

**Ready to test?** Upload a video from this folder to your deployed application!

**Need videos?** Use the FFmpeg commands above to generate test videos.

**Questions?** Check the main [README.md](../README.md) or [FAQ.md](../FAQ.md)

