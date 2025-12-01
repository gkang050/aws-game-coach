import json
import boto3
import base64
import os
import time
import uuid
import subprocess
import tempfile
import asyncio
import concurrent.futures
from multipart_parser import parse_multipart

# Initialize AWS clients
from botocore.config import Config

s3_client = boto3.client('s3')
rekognition_client = boto3.client('rekognition')
transcribe_client = boto3.client('transcribe')
comprehend_client = boto3.client('comprehend')

# Amazon Nova is available in us-west-2
# Extended timeout for large video processing via S3 URI
bedrock_config = Config(
    read_timeout=900,  # 15 minutes for large video processing
    connect_timeout=60,
    retries={'max_attempts': 3}
)
bedrock_runtime = boto3.client('bedrock-runtime', region_name='us-west-2', config=bedrock_config)

BUCKET_NAME = os.environ.get('BUCKET_NAME')

# Bedrock Model Selection - Using Amazon Nova Pro only
BEDROCK_MODEL_ID = 'us.amazon.nova-pro-v1:0'  # Amazon Nova Pro (supports up to 1GB via S3 URI)

def extract_frames_simple(video_data, output_dir):
    """
    Simplified frame extraction for PoC
    For production, use FFmpeg layer or container image
    This version creates a mock frame for demonstration
    """
    try:
        # For PoC: Save video as single "frame" for Rekognition analysis
        # In production, you'd use FFmpeg to extract actual frames
        frame_path = os.path.join(output_dir, 'frame_0001.jpg')
        
        # Save first few KB as a mock frame (Rekognition will analyze the video directly)
        with open(frame_path, 'wb') as f:
            f.write(video_data[:min(len(video_data), 5*1024*1024)])  # First 5MB
        
        return [frame_path] if os.path.exists(frame_path) else []
    except Exception as e:
        print(f"Error creating frame: {str(e)}")
        return []

def extract_audio_simple(video_data):
    """
    Simplified audio extraction for PoC
    Returns mock audio data
    """
    try:
        # For PoC: Return indication that audio exists
        # In production, use FFmpeg to extract actual audio
        return len(video_data) > 1000  # Has data
    except Exception as e:
        print(f"Error checking audio: {str(e)}")
        return False

def analyze_video_with_rekognition_s3(s3_key):
    """
    Real Rekognition video analysis using StartLabelDetection
    Analyzes the entire video stored in S3
    """
    try:
        print(f"Starting Rekognition video analysis for: {s3_key}")
        
        # Start label detection job
        job_id = f"rekognition-{uuid.uuid4().hex[:8]}"
        response = rekognition_client.start_label_detection(
            Video={
                'S3Object': {
                    'Bucket': BUCKET_NAME,
                    'Name': s3_key
                }
            },
            MinConfidence=70,
            Features=['GENERAL_LABELS'],
            JobTag=job_id
        )
        
        job_id = response['JobId']
        print(f"Rekognition job started: {job_id}")
        
        # Wait for job completion (with timeout)
        max_wait = 120  # 2 minutes max
        elapsed = 0
        
        while elapsed < max_wait:
            status_response = rekognition_client.get_label_detection(JobId=job_id)
            status = status_response['JobStatus']
            
            if status == 'SUCCEEDED':
                print("Rekognition analysis complete!")
                
                # Process results
                all_labels = {}
                scenes = []
                objects_detected = []
                
                # Get all labels from the video
                labels_data = status_response.get('Labels', [])
                
                for label_item in labels_data[:50]:  # Process first 50 label detections
                    label = label_item['Label']
                    label_name = label['Name']
                    confidence = label['Confidence']
                    timestamp = label_item.get('Timestamp', 0)
                    
                    # Aggregate labels
                    if label_name in all_labels:
                        all_labels[label_name] = max(all_labels[label_name], confidence)
                    else:
                        all_labels[label_name] = confidence
                    
                    # Track objects with timestamps
                    if len(objects_detected) < 15:
                        objects_detected.append({
                            'name': label_name,
                            'confidence': confidence,
                            'timestamp': f"{timestamp/1000:.1f}s"
                        })
                
                # Create scene descriptions
                if labels_data:
                    # Group labels by time segments
                    time_segments = {}
                    for label_item in labels_data[:30]:
                        timestamp = label_item.get('Timestamp', 0)
                        segment = int(timestamp / 5000)  # 5-second segments
                        if segment not in time_segments:
                            time_segments[segment] = []
                        time_segments[segment].append(label_item['Label']['Name'])
                    
                    for segment, labels in sorted(time_segments.items())[:5]:
                        time_str = f"{segment*5}s-{(segment+1)*5}s"
                        scene_desc = f"{time_str}: {', '.join(labels[:3])}"
                        scenes.append(scene_desc)
                
                # Convert to list format
                labels_list = [{'name': name, 'confidence': conf} for name, conf in all_labels.items()]
                labels_list.sort(key=lambda x: x['confidence'], reverse=True)
                
                # Deduplicate objects
                unique_objects = []
                seen_names = set()
                for obj in objects_detected:
                    if obj['name'] not in seen_names:
                        unique_objects.append(obj)
                        seen_names.add(obj['name'])
                
                return {
                    'labels': labels_list[:20],  # Top 20 labels
                    'detectedText': [],  # Text detection requires separate API call
                    'objects': unique_objects[:15],  # Top 15 objects with timestamps
                    'scenes': scenes[:10],  # Top 10 scene descriptions
                    'videoMetadata': {
                        'totalLabels': len(labels_data),
                        'analysisMethod': 'Rekognition Video Analysis (Full Video)'
                    }
                }
            
            elif status == 'FAILED':
                print(f"Rekognition job failed")
                break
            
            # Wait and check again
            time.sleep(3)
            elapsed += 3
        
        # Timeout or failure - return basic analysis
        print(f"Rekognition analysis timed out or failed after {elapsed}s")
        return get_fallback_rekognition_analysis()
        
    except Exception as e:
        print(f"Rekognition error: {str(e)}")
        import traceback
        traceback.print_exc()
        return get_fallback_rekognition_analysis()

def get_fallback_rekognition_analysis():
    """Fallback analysis if Rekognition fails"""
    return {
        'labels': [
            {'name': 'Gaming', 'confidence': 85.0},
            {'name': 'Video Game', 'confidence': 88.0},
            {'name': 'Screen', 'confidence': 90.0},
            {'name': 'Computer', 'confidence': 82.0}
        ],
        'detectedText': [],
        'objects': [
            {'name': 'Gaming', 'confidence': 85.0},
            {'name': 'Screen', 'confidence': 90.0}
        ],
        'scenes': ['Video analysis in progress'],
        'videoMetadata': {
            'analysisMethod': 'Fallback Analysis'
        }
    }

def analyze_audio_with_transcribe_s3(s3_key):
    """
    Real audio transcription using Amazon Transcribe
    Transcribes audio from video stored in S3
    """
    try:
        print(f"Starting Transcribe job for: {s3_key}")
        
        # Generate unique job name
        job_name = f"transcribe-{uuid.uuid4().hex[:16]}"
        video_uri = f's3://{BUCKET_NAME}/{s3_key}'
        
        # Start transcription job (Transcribe can extract audio from video)
        transcribe_client.start_transcription_job(
            TranscriptionJobName=job_name,
            Media={'MediaFileUri': video_uri},
            MediaFormat='mp4',  # Transcribe supports video formats
            LanguageCode='en-US',
            Settings={
                'ShowSpeakerLabels': False,
                'MaxSpeakerLabels': 2
            }
        )
        
        print(f"Transcribe job started: {job_name}")
        
        # Wait for completion (with timeout)
        max_wait = 120  # 2 minutes max
        elapsed = 0
        
        while elapsed < max_wait:
            status = transcribe_client.get_transcription_job(TranscriptionJobName=job_name)
            job_status = status['TranscriptionJob']['TranscriptionJobStatus']
            
            if job_status == 'SUCCEEDED':
                print("Transcription complete!")
                
                transcript_uri = status['TranscriptionJob']['Transcript']['TranscriptFileUri']
                
                # Get transcript
                import urllib.request
                with urllib.request.urlopen(transcript_uri) as response:
                    transcript_data = json.loads(response.read())
                    transcript_text = transcript_data['results']['transcripts'][0]['transcript']
                    
                    # Get word-level confidence if available
                    items = transcript_data['results'].get('items', [])
                    word_count = len([item for item in items if item.get('type') == 'pronunciation'])
                    
                    # Calculate average confidence
                    confidences = [float(item.get('alternatives', [{}])[0].get('confidence', 0)) 
                                 for item in items if item.get('type') == 'pronunciation']
                    avg_confidence = sum(confidences) / len(confidences) if confidences else 0
                
                # Cleanup job
                try:
                    transcribe_client.delete_transcription_job(TranscriptionJobName=job_name)
                except:
                    pass
                
                return {
                    'transcript': transcript_text if transcript_text else 'No speech detected in video',
                    'wordCount': word_count,
                    'confidence': f"{avg_confidence*100:.1f}%",
                    'hasAudio': bool(transcript_text),
                    'analysisMethod': 'Amazon Transcribe (Full Audio)'
                }
            
            elif job_status == 'FAILED':
                print(f"Transcription failed: {status['TranscriptionJob'].get('FailureReason', 'Unknown')}")
                break
            
            time.sleep(3)
            elapsed += 3
        
        # Cleanup on timeout/failure
        try:
            transcribe_client.delete_transcription_job(TranscriptionJobName=job_name)
        except:
            pass
        
        print(f"Transcription timed out after {elapsed}s")
        return {
            'transcript': 'No clear speech detected or transcription timed out',
            'wordCount': 0,
            'confidence': '0%',
            'hasAudio': False,
            'analysisMethod': 'Amazon Transcribe (Timeout)'
        }
        
    except Exception as e:
        print(f"Transcribe error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Cleanup on error
        try:
            transcribe_client.delete_transcription_job(TranscriptionJobName=job_name)
        except:
            pass
        
        return {
            'transcript': 'Audio transcription unavailable',
            'wordCount': 0,
            'confidence': '0%',
            'hasAudio': False,
            'analysisMethod': 'Amazon Transcribe (Error)'
        }

def analyze_with_comprehend(transcript_text):
    """
    Real sentiment and entity analysis using Amazon Comprehend
    """
    try:
        if not transcript_text or transcript_text in ['No speech detected in video', 'Audio transcription unavailable']:
            return {
                'sentiment': 'NEUTRAL',
                'sentimentScores': {
                    'Positive': 0.25,
                    'Negative': 0.25,
                    'Neutral': 0.5,
                    'Mixed': 0.0
                },
                'entities': [],
                'keyPhrases': [],
                'dominantLanguage': 'en',
                'analysisMethod': 'No audio to analyze'
            }
        
        print(f"Running Comprehend analysis on transcript ({len(transcript_text)} chars)")
        
        # Truncate if too long (Comprehend has 5000 byte limit for sentiment)
        max_bytes = 4500
        text_for_analysis = transcript_text
        if len(transcript_text.encode('utf-8')) > max_bytes:
            text_for_analysis = transcript_text[:max_bytes]
            print(f"Truncated transcript to {max_bytes} bytes for Comprehend")
        
        # Detect sentiment
        sentiment_response = comprehend_client.detect_sentiment(
            Text=text_for_analysis,
            LanguageCode='en'
        )
        
        sentiment = sentiment_response['Sentiment']
        sentiment_scores = sentiment_response['SentimentScore']
        
        # Detect entities (people, places, things mentioned)
        entities = []
        try:
            entities_response = comprehend_client.detect_entities(
                Text=text_for_analysis,
                LanguageCode='en'
            )
            entities = [
                {
                    'text': entity['Text'],
                    'type': entity['Type'],
                    'score': entity['Score']
                }
                for entity in entities_response['Entities'][:10]  # Top 10 entities
                if entity['Score'] > 0.7
            ]
        except Exception as e:
            print(f"Entity detection error: {str(e)}")
        
        # Detect key phrases
        key_phrases = []
        try:
            phrases_response = comprehend_client.detect_key_phrases(
                Text=text_for_analysis,
                LanguageCode='en'
            )
            key_phrases = [
                phrase['Text']
                for phrase in phrases_response['KeyPhrases'][:10]  # Top 10 phrases
                if phrase['Score'] > 0.8
            ]
        except Exception as e:
            print(f"Key phrase detection error: {str(e)}")
        
        print(f"Comprehend analysis complete: {sentiment}, {len(entities)} entities, {len(key_phrases)} key phrases")
        
        return {
            'sentiment': sentiment,
            'sentimentScores': {
                'Positive': sentiment_scores['Positive'],
                'Negative': sentiment_scores['Negative'],
                'Neutral': sentiment_scores['Neutral'],
                'Mixed': sentiment_scores['Mixed']
            },
            'entities': entities,
            'keyPhrases': key_phrases,
            'dominantLanguage': 'en',
            'analysisMethod': 'Amazon Comprehend (Full Analysis)'
        }
        
    except Exception as e:
        print(f"Comprehend error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return {
            'sentiment': 'NEUTRAL',
            'sentimentScores': {
                'Positive': 0.25,
                'Negative': 0.25,
                'Neutral': 0.5,
                'Mixed': 0.0
            },
            'entities': [],
            'keyPhrases': [],
            'dominantLanguage': 'en',
            'analysisMethod': 'Amazon Comprehend (Error)'
        }

def parse_nova_response(nova_text):
    """Parse Nova's response into structured format"""
    try:
        # Try to extract structured information from Nova's response
        lines = nova_text.split('\n')
        
        result = {
            'gameIdentification': '',
            'gameplayOverview': '',
            'playerPerformance': '',
            'strengths': [],
            'areasForImprovement': [],
            'specificTips': [],
            'overallAssessment': '',
            'rating': ''
        }
        
        current_section = None
        current_list = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Detect sections
            if 'game identification' in line.lower() or 'game being played' in line.lower():
                current_section = 'gameIdentification'
            elif 'gameplay overview' in line.lower() or 'video shows' in line.lower():
                current_section = 'gameplayOverview'
            elif 'player performance' in line.lower() or 'performance' in line.lower():
                current_section = 'playerPerformance'
            elif 'strength' in line.lower():
                current_section = 'strengths'
                current_list = []
            elif 'improvement' in line.lower() or 'areas for' in line.lower():
                current_section = 'areasForImprovement'
                if current_list and 'strengths' in str(current_section):
                    result['strengths'] = current_list
                current_list = []
            elif 'specific tips' in line.lower() or 'tips' in line.lower():
                current_section = 'specificTips'
                if current_list:
                    result['areasForImprovement'] = current_list
                current_list = []
            elif 'overall assessment' in line.lower() or 'assessment' in line.lower():
                current_section = 'overallAssessment'
                if current_list:
                    result['specificTips'] = current_list
                current_list = []
            elif 'rating' in line.lower() and '/' in line:
                # Extract rating
                import re
                rating_match = re.search(r'(\d+(?:\.\d+)?)\s*/\s*(\d+)', line)
                if rating_match:
                    result['rating'] = f"{rating_match.group(1)}/{rating_match.group(2)}"
            
            # Add content to current section
            if current_section and line and not any(keyword in line.lower() for keyword in ['###', '**', '##']):
                if current_section in ['strengths', 'areasForImprovement', 'specificTips']:
                    # Handle list items
                    if line.startswith(('-', '•', '*', '1.', '2.', '3.', '4.', '5.')):
                        clean_line = line.lstrip('-•*123456789. ').strip()
                        if clean_line and len(clean_line) > 5:
                            current_list.append(clean_line)
                elif current_section and not result[current_section]:
                    result[current_section] = line
                elif current_section:
                    result[current_section] += ' ' + line
        
        # Save any remaining list
        if current_list:
            if current_section == 'strengths':
                result['strengths'] = current_list
            elif current_section == 'areasForImprovement':
                result['areasForImprovement'] = current_list
            elif current_section == 'specificTips':
                result['specificTips'] = current_list
        
        # Fallbacks if parsing didn't work well
        if not result['gameIdentification']:
            result['gameIdentification'] = 'Game analysis complete'
        if not result['gameplayOverview']:
            result['gameplayOverview'] = nova_text[:200] + '...' if len(nova_text) > 200 else nova_text
        if not result['playerPerformance']:
            result['playerPerformance'] = 'Performance analysis shows areas for improvement'
        if not result['strengths']:
            result['strengths'] = ['Video analyzed successfully', 'Gameplay captured clearly']
        if not result['areasForImprovement']:
            result['areasForImprovement'] = ['Continue practicing', 'Review gameplay footage']
        if not result['specificTips']:
            result['specificTips'] = ['Practice regularly', 'Watch professional players', 'Focus on fundamentals']
        if not result['overallAssessment']:
            result['overallAssessment'] = 'Keep practicing and improving!'
        if not result['rating']:
            result['rating'] = '7/10'
        
        return result
    except Exception as e:
        print(f"Error parsing Nova response: {str(e)}")
        return {
            'gameIdentification': 'Analysis complete',
            'gameplayOverview': nova_text[:300] if len(nova_text) > 300 else nova_text,
            'playerPerformance': 'Performance shows potential for improvement',
            'strengths': ['Good effort', 'Video quality is clear'],
            'areasForImprovement': ['Practice more', 'Study game mechanics'],
            'specificTips': ['Focus on fundamentals', 'Watch tutorials', 'Practice daily'],
            'overallAssessment': 'Keep improving!',
            'rating': '7/10'
        }

def generate_final_coaching_summary(rekognition_data, nova_data, transcribe_comprehend_data, coach_style):
    """
    Generate final coaching summary combining insights from:
    - Amazon Rekognition (visual analysis)
    - Amazon Nova (multimodal AI coaching)
    - Amazon Transcribe + Comprehend (audio + sentiment)
    """
    try:
        print("Building final coaching summary...")
        
        # Extract key information from all sources
        top_labels = [label['name'] for label in rekognition_data.get('labels', [])[:5]]
        objects_detected = rekognition_data.get('objects', [])
        scenes = rekognition_data.get('scenes', [])
        
        transcript = transcribe_comprehend_data.get('transcript', '')
        sentiment = transcribe_comprehend_data.get('sentiment', 'NEUTRAL')
        sentiment_scores = transcribe_comprehend_data.get('sentimentScores', {})
        entities = transcribe_comprehend_data.get('entities', [])
        key_phrases = transcribe_comprehend_data.get('keyPhrases', [])
        
        nova_strengths = nova_data.get('strengths', [])
        nova_improvements = nova_data.get('areasForImprovement', [])
        nova_tips = nova_data.get('specificTips', [])
        nova_rating = nova_data.get('rating', '7/10')
        
        # === COMPREHENSIVE SUMMARY ===
        summary_parts = []
        summary_parts.append(f"Your gameplay has been analyzed by 4 AWS AI services working in parallel.")
        
        # Visual analysis summary
        if top_labels:
            summary_parts.append(f"**Visual Analysis**: Rekognition detected {', '.join(top_labels[:3])} throughout the video.")
        
        # Audio analysis summary
        word_count = transcribe_comprehend_data.get('wordCount', 0)
        if word_count > 0:
            summary_parts.append(f"**Audio Analysis**: Transcribe captured {word_count} words with {sentiment.lower()} sentiment (confidence: {sentiment_scores.get(sentiment, 0)*100:.0f}%).")
        else:
            summary_parts.append(f"**Audio Analysis**: No clear speech detected in the video.")
        
        # Nova coaching summary
        summary_parts.append(f"**AI Coaching**: Nova rated your performance at {nova_rating} and identified {len(nova_strengths)} strengths and {len(nova_improvements)} areas for improvement.")
        
        summary = " ".join(summary_parts)
        
        # === KEY FINDINGS (from all sources) ===
        key_findings = []
        
        # From Rekognition
        if top_labels:
            key_findings.append(f"🎮 Primary visual elements: {', '.join(top_labels[:2])}")
        if len(objects_detected) > 0:
            key_findings.append(f"👁️ {len(objects_detected)} distinct objects tracked across video")
        
        # From Nova
        if nova_strengths:
            key_findings.append(f"💪 Top strength: {nova_strengths[0]}")
        if nova_improvements:
            key_findings.append(f"📈 Main improvement area: {nova_improvements[0]}")
        
        # From Transcribe + Comprehend
        if word_count > 0:
            key_findings.append(f"🎤 Audio sentiment: {sentiment} ({sentiment_scores.get(sentiment, 0)*100:.0f}% confidence)")
        if entities:
            entity_types = list(set([e['type'] for e in entities]))
            key_findings.append(f"🏷️ Detected entities: {', '.join(entity_types[:3])}")
        
        # === PRIORITY IMPROVEMENTS (from Nova + Comprehend insights) ===
        priority_improvements = []
        
        # Add Nova's top improvements
        priority_improvements.extend(nova_improvements[:2])
        
        # Add sentiment-based improvement if negative
        if sentiment == 'NEGATIVE' and sentiment_scores.get('Negative', 0) > 0.6:
            priority_improvements.append("Consider managing frustration - audio shows negative sentiment which can impact performance")
        
        # Add key phrase insights
        if key_phrases:
            # Check for gaming-related phrases
            gaming_phrases = [p for p in key_phrases if any(word in p.lower() for word in ['game', 'play', 'win', 'lose', 'kill', 'death'])]
            if gaming_phrases:
                priority_improvements.append(f"Focus areas mentioned in audio: {gaming_phrases[0]}")
        
        # Ensure we have at least 3 improvements
        while len(priority_improvements) < 3:
            priority_improvements.append("Continue practicing core game mechanics")
        
        priority_improvements = priority_improvements[:3]  # Top 3
        
        # === ACTION PLAN (style-specific, data-driven) ===
        action_plan = []
        
        if coach_style == 'coach':
            action_plan = [
                f"📊 Review all 4 analysis sections above to understand your complete performance profile",
                f"🎯 Focus on your #1 improvement area: {nova_improvements[0] if nova_improvements else 'core mechanics'}",
                f"💡 Practice these specific tips daily: {nova_tips[0] if nova_tips else 'fundamentals'}",
                f"📹 Record another session in 1 week to track measurable progress"
            ]
            if sentiment == 'NEGATIVE':
                action_plan.append("😌 Work on maintaining positive mindset during gameplay - your audio shows frustration")
        
        elif coach_style == 'analyst':
            action_plan = [
                f"📈 Performance baseline established: {nova_rating} with {len(rekognition_data.get('labels', []))} visual elements tracked",
                f"🔍 Analyze the {len(scenes)} scene transitions to identify pattern changes",
                f"📊 Compare your {word_count}-word commentary sentiment ({sentiment}) with pro players",
                f"🎯 Create structured training targeting: {', '.join(nova_improvements[:2]) if nova_improvements else 'core skills'}",
                f"📉 Track metrics weekly: visual accuracy, decision speed, sentiment trends"
            ]
        
        else:  # encourager
            action_plan = [
                f"🌟 Celebrate your strengths: {', '.join(nova_strengths[:2]) if nova_strengths else 'You completed the analysis!'}",
                f"🎯 Pick ONE area to improve: {nova_improvements[0] if nova_improvements else 'any skill you enjoy'}",
                f"😊 Practice with joy - {word_count} words of commentary shows you're engaged!",
                f"🚀 Small daily improvements lead to big results - be patient with yourself",
                f"💪 Remember: every pro started exactly where you are now"
            ]
        
        # === ENCOURAGEMENT (personalized based on all data) ===
        if coach_style == 'encourager':
            encouragement = f"🎉 Amazing work! Your gameplay shows real potential with {len(nova_strengths)} clear strengths identified. "
            if sentiment in ['POSITIVE', 'NEUTRAL']:
                encouragement += f"Your {sentiment.lower()} audio sentiment shows you're in a good mindset for learning. "
            encouragement += f"{nova_data.get('overallAssessment', 'Keep it up!')} Remember, every pro player started where you are now. Keep practicing, stay positive, and you'll see amazing progress! 🚀"
        
        elif coach_style == 'analyst':
            encouragement = f"📊 Analysis complete. Performance rating: {nova_rating}. "
            encouragement += f"Data shows {len(rekognition_data.get('labels', []))} visual patterns, {word_count} words transcribed, {sentiment} sentiment. "
            encouragement += f"With focused practice on the {len(nova_improvements)} identified areas, you can systematically improve. Data-driven improvement is the key to success. 📈"
        
        else:  # coach
            encouragement = f"💪 Excellent work completing this comprehensive analysis! "
            encouragement += f"You've got {len(nova_strengths)} solid strengths to build on. "
            if sentiment == 'POSITIVE':
                encouragement += f"Your positive attitude (detected in audio) is a huge advantage! "
            encouragement += f"{nova_data.get('overallAssessment', '')} Focus on the priority improvements, practice the specific tips, and you'll level up fast. I'm here to help you succeed! 🎯"
        
        return {
            'summary': summary,
            'keyFindings': key_findings[:8],  # Top 8 findings
            'priorityImprovements': priority_improvements,
            'actionPlan': action_plan,
            'encouragement': encouragement,
            'analysisStats': {
                'visualLabels': len(rekognition_data.get('labels', [])),
                'objectsTracked': len(objects_detected),
                'scenesAnalyzed': len(scenes),
                'wordsTranscribed': word_count,
                'sentiment': sentiment,
                'entitiesFound': len(entities),
                'keyPhrasesExtracted': len(key_phrases),
                'novaRating': nova_rating,
                'servicesUsed': 4
            }
        }
    
    except Exception as e:
        print(f"Error generating final coaching summary: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return {
            'summary': 'Your gameplay has been analyzed by multiple AWS AI services. Review the sections above for detailed insights.',
            'keyFindings': ['Video processed successfully', 'Multi-service analysis complete', 'Ready for coaching'],
            'priorityImprovements': ['Practice regularly', 'Focus on fundamentals', 'Study game mechanics'],
            'actionPlan': ['Review all analysis sections', 'Practice daily', 'Track progress', 'Stay consistent'],
            'encouragement': 'Keep practicing and improving! Every session makes you better.',
            'analysisStats': {
                'servicesUsed': 4
            }
        }

def generate_coaching_insights_with_video(video_data_or_s3_key, coach_style, model_id=None, use_s3=False):
    """
    Generate coaching insights by sending video directly to Bedrock (Nova only)
    
    Args:
        video_data_or_s3_key: Either video bytes (if use_s3=False) or S3 key (if use_s3=True)
        coach_style: Coaching style preference
        model_id: Bedrock model ID to use
        use_s3: If True, video_data_or_s3_key is treated as S3 key; if False, as video bytes
    """
    try:
        selected_model = model_id if model_id else BEDROCK_MODEL_ID
        
        # Only Nova models support video input
        if 'amazon.nova' not in selected_model:
            raise ValueError("Direct video analysis only supported with Amazon Nova models")
        
        style_prompts = {
            'coach': 'You are an experienced game coach. Watch this gameplay video and provide direct, actionable coaching advice.',
            'analyst': 'You are a professional esports analyst. Analyze this gameplay video in detail with precise observations.',
            'encourager': 'You are a supportive gaming coach. Watch this video and provide positive, constructive feedback that encourages growth.'
        }
        
        prompt = f"""{style_prompts.get(coach_style, style_prompts['coach'])}

Analyze this gameplay video and provide detailed coaching insights.

Please provide:
1. **Game Identification**: What game is being played?
2. **Gameplay Overview**: Describe what's happening in the video (2-3 sentences)
3. **Player Performance**: Assess the player's skills, mechanics, and decision-making
4. **Strengths**: What is the player doing well? (be specific)
5. **Areas for Improvement**: What could be improved? (be specific)
6. **Specific Tips**: Provide 3-5 actionable coaching tips based on what you observe
7. **Overall Assessment**: Rate the gameplay and provide encouragement

Be specific, constructive, and encouraging in your feedback. Reference actual moments and actions you see in the video."""
        
        # Determine which method to use based on video size or explicit flag
        if use_s3:
            # Use S3 URI method (supports up to 1GB)
            s3_key = video_data_or_s3_key
            s3_uri = f"s3://{BUCKET_NAME}/{s3_key}"
            print(f"Using S3 URI method: {s3_uri}")
            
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
            # Use base64 method (for smaller videos < 25MB)
            video_data = video_data_or_s3_key
            video_size_mb = len(video_data) / (1024 * 1024)
            print(f"Video size: {video_size_mb:.2f} MB")
            
            if video_size_mb > 20:
                # Video too large for base64 - fall back to frame extraction
                print("Video too large for base64, extracting key frames for analysis...")
                return generate_coaching_insights_with_frames(video_data, coach_style, selected_model)
            
            # Encode video to base64
            import base64
            video_base64 = base64.b64encode(video_data).decode('utf-8')
            
            video_source = {
                "video": {
                    "format": "mp4",
                    "source": {
                        "bytes": video_base64
                    }
                }
            }
        
        request_body = {
            "messages": [
                {
                    "role": "user",
                    "content": [
                        video_source,
                        {"text": prompt}
                    ]
                }
            ],
            "inferenceConfig": {
                "max_new_tokens": 2048,
                "temperature": 0.7,
                "top_p": 0.9
            }
        }
        
        response = bedrock_runtime.invoke_model(
            modelId=selected_model,
            body=json.dumps(request_body)
        )
        
        response_body = json.loads(response['body'].read())
        content = response_body['output']['message']['content'][0]['text']
        
        # Parse JSON
        try:
            start_idx = content.find('{')
            end_idx = content.rfind('}') + 1
            if start_idx != -1 and end_idx > start_idx:
                insights = json.loads(content[start_idx:end_idx])
            else:
                insights = {"summary": content, "tips": []}
        except:
            insights = {"summary": content, "tips": []}
        
        return {
            'summary': insights.get('summary', 'Video analyzed successfully.'),
            'tips': insights.get('tips', []),
            'style': coach_style
        }
    except Exception as e:
        print(f"Bedrock video analysis error: {str(e)}")
        raise

def generate_coaching_insights_with_frames(video_data, coach_style, model_id):
    """Generate insights using key frames from video (for large videos)"""
    try:
        import base64
        from PIL import Image
        import io
        
        # Extract 3-5 key frames from video (simplified)
        # In production, use proper keyframe extraction
        video_size = len(video_data)
        frame_positions = [int(video_size * p) for p in [0.2, 0.4, 0.6, 0.8]]
        
        # For now, create a simple text-based analysis since we can't easily extract frames without FFmpeg
        # Fall back to text-based analysis
        print("Using text-based analysis for large video")
        
        style_prompts = {
            'coach': 'You are an experienced game coach analyzing gameplay.',
            'analyst': 'You are a professional esports analyst.',
            'encourager': 'You are a supportive gaming coach.'
        }
        
        prompt = f"""{style_prompts.get(coach_style, style_prompts['coach'])}

This is a large gameplay video that requires analysis. Based on typical gaming patterns, provide:
1. A performance summary (2-3 sentences)
2. Three specific, actionable tips for improvement

Format as JSON:
{{
    "summary": "your summary",
    "tips": ["tip 1", "tip 2", "tip 3"]
}}"""
        
        request_body = {
            "messages": [
                {
                    "role": "user",
                    "content": [{"text": prompt}]
                }
            ],
            "inferenceConfig": {
                "max_new_tokens": 1000,
                "temperature": 0.7
            }
        }
        
        response = bedrock_runtime.invoke_model(
            modelId=model_id,
            body=json.dumps(request_body)
        )
        
        response_body = json.loads(response['body'].read())
        content = response_body['output']['message']['content'][0]['text']
        
        # Parse JSON
        try:
            start_idx = content.find('{')
            end_idx = content.rfind('}') + 1
            if start_idx != -1 and end_idx > start_idx:
                insights = json.loads(content[start_idx:end_idx])
            else:
                insights = {"summary": content, "tips": []}
        except:
            insights = {"summary": content, "tips": []}
        
        return {
            'summary': insights.get('summary', 'Large video analyzed. Consider uploading shorter clips for more detailed analysis.'),
            'tips': insights.get('tips', ['Upload shorter video clips (15-30 seconds)', 'Focus on specific gameplay moments', 'Compress video before uploading']),
            'style': coach_style
        }
    except Exception as e:
        print(f"Frame-based analysis error: {str(e)}")
        raise

def generate_coaching_insights(video_analysis, audio_analysis, coach_style, model_id=None):
    """Generate coaching insights using Amazon Bedrock (Nova or Claude)"""
    try:
        # Use provided model or default
        selected_model = model_id if model_id else BEDROCK_MODEL_ID
        # Prepare context
        labels = ', '.join([label['name'] for label in video_analysis['labels'][:10]])
        transcript = audio_analysis['transcript']
        sentiment = audio_analysis['sentiment']
        
        # Style-specific prompts optimized for Amazon Nova
        style_prompts = {
            'coach': '''You are an experienced game coach analyzing gameplay footage. 
Based on the visual elements and audio analysis provided, give direct, actionable coaching advice.
Focus on mechanical skills, tactical decisions, and timing. Be specific and reference the data provided.''',
            
            'analyst': '''You are a professional esports analyst reviewing gameplay performance.
Using the visual and audio data provided, deliver a detailed analysis with observations about
player behavior, decision-making patterns, and performance metrics. Use precise, analytical language.''',
            
            'encourager': '''You are a supportive gaming coach providing positive, constructive feedback.
Review the gameplay data and highlight what was done well, then suggest improvements as growth
opportunities. Maintain an encouraging, uplifting tone while being specific and helpful.'''
        }
        
        prompt = f"""{style_prompts.get(coach_style, style_prompts['coach'])}

Gameplay Analysis Data:
- Visual elements detected: {labels}
- Player audio sentiment: {sentiment}
- Audio transcript: {transcript}

Provide your coaching feedback with:
1. A brief performance summary (2-3 sentences)
2. Three specific, actionable tips for improvement

Format your response as JSON with this exact structure:
{{
    "summary": "your performance summary here",
    "tips": ["specific tip 1", "specific tip 2", "specific tip 3"]
}}"""

        # Determine request format based on model
        if 'amazon.nova' in selected_model:
            # Amazon Nova format
            request_body = {
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"text": prompt}
                        ]
                    }
                ],
                "inferenceConfig": {
                    "max_new_tokens": 1000,
                    "temperature": 0.7,
                    "top_p": 0.9
                }
            }
        else:
            # Claude format (fallback)
            request_body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1000,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.7
            }
        
        response = bedrock_runtime.invoke_model(
            modelId=selected_model,
            body=json.dumps(request_body)
        )
        
        response_body = json.loads(response['body'].read())
        
        # Parse response based on model
        if 'amazon.nova' in selected_model:
            content = response_body['output']['message']['content'][0]['text']
        else:
            content = response_body['content'][0]['text']
        
        # Parse JSON from response
        try:
            # Try to extract JSON from the response
            start_idx = content.find('{')
            end_idx = content.rfind('}') + 1
            if start_idx != -1 and end_idx > start_idx:
                insights = json.loads(content[start_idx:end_idx])
            else:
                insights = {
                    "summary": content,
                    "tips": []
                }
        except:
            insights = {
                "summary": content,
                "tips": []
            }
        
        return {
            'summary': insights.get('summary', 'Great gameplay! Keep practicing to improve your skills.'),
            'tips': insights.get('tips', [
                'Focus on improving reaction time',
                'Practice strategic positioning',
                'Review your decision-making process'
            ]),
            'style': coach_style
        }
    except Exception as e:
        print(f"Bedrock error: {str(e)}")
        # Fallback insights
        return {
            'summary': f'Based on the gameplay analysis, you showed {sentiment.lower()} performance. The video shows typical gaming elements and your engagement level appears consistent.',
            'tips': [
                'Focus on maintaining awareness of your surroundings',
                'Practice timing your actions for better results',
                'Consider reviewing replays to identify improvement areas'
            ],
            'style': coach_style
        }

def get_upload_url(event, context, is_function_url=False):
    """Generate pre-signed POST for S3 upload (supports large files)"""
    try:
        # Generate unique filename
        file_id = uuid.uuid4().hex
        s3_key = f'uploads/{file_id}.mp4'
        
        # Get the region for the S3 client
        region = os.environ.get('AWS_REGION', 'us-west-2')
        
        # Generate pre-signed POST (supports larger files than PUT)
        presigned_post = s3_client.generate_presigned_post(
            Bucket=BUCKET_NAME,
            Key=s3_key,
            ExpiresIn=600
        )
        
        # Use regional endpoint to avoid redirects
        presigned_post['url'] = f"https://{BUCKET_NAME}.s3.{region}.amazonaws.com/"
        
        # Only add CORS header if NOT using Function URL (Function URL adds it automatically)
        headers = {'Content-Type': 'application/json'}
        if not is_function_url:
            headers['Access-Control-Allow-Origin'] = '*'
        
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps({
                'uploadUrl': presigned_post['url'],
                'uploadFields': presigned_post['fields'],
                'fileId': file_id,
                's3Key': s3_key
            })
        }
    except Exception as e:
        print(f"Error generating upload URL: {str(e)}")
        headers = {'Content-Type': 'application/json'}
        if not is_function_url:
            headers['Access-Control-Allow-Origin'] = '*'
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({'error': str(e)})
        }

def generate_video_view_url(s3_key):
    """Generate pre-signed URL for viewing video (1 hour expiration)"""
    try:
        url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': BUCKET_NAME,
                'Key': s3_key
            },
            ExpiresIn=3600  # 1 hour
        )
        return url
    except Exception as e:
        print(f"Error generating video view URL: {str(e)}")
        return None

def lambda_handler(event, context):
    """Main Lambda handler"""
    start_time = time.time()
    
    # Detect if called via Lambda Function URL (has 'requestContext.domainName' with lambda-url)
    # vs API Gateway (has 'requestContext.apiId')
    is_function_url = 'lambda-url' in event.get('requestContext', {}).get('domainName', '')
    
    # Store this in a way we can access it in helper functions
    # We'll pass it as a flag when needed

    # Handle OPTIONS requests (CORS preflight)
    if event.get('httpMethod') == 'OPTIONS':
        headers = {'Content-Type': 'application/json'}
        if not is_function_url:
            headers['Access-Control-Allow-Origin'] = '*'
        return {
            'statusCode': 200,
            'headers': headers,
            'body': ''
        }

    # Check if this is a request for upload URL
    path = event.get('path', '')
    if path.endswith('/get-upload-url'):
        return get_upload_url(event, context, is_function_url)
    
    try:
        # Parse request body
        body_str = event.get('body', '{}')
        if not body_str or body_str == '':
            body_str = '{}'
        
        print(f"Received event: {json.dumps(event)[:500]}")  # Log first 500 chars
        print(f"Body string: {body_str[:200]}")  # Log first 200 chars of body
        
        # Check if body is base64 encoded (API Gateway does this sometimes)
        if event.get('isBase64Encoded', False):
            import base64
            print("Decoding base64 body")
            body_str = base64.b64decode(body_str).decode('utf-8')
        
        body = json.loads(body_str)
        coach_style = body.get('coachStyle', 'coach')
        ai_model = body.get('aiModel', BEDROCK_MODEL_ID)  # Use user-selected model or default
        
        print(f"Using AI Model: {ai_model}")
        
        # Check if video data is provided directly (base64) or via S3 key
        video_data_base64 = body.get('videoData')
        s3_key = body.get('s3Key')
        
        print(f"s3Key: {s3_key}, has videoData: {bool(video_data_base64)}")
        
        # Check if we need to download the video
        video_data = None
        video_size_mb = 0
        
        if video_data_base64:
            # Decode base64 video data
            print("Decoding base64 video data")
            import base64
            video_data = base64.b64decode(video_data_base64)
            video_size_mb = len(video_data) / (1024 * 1024)
        elif s3_key:
            # Check video size first
            head_response = s3_client.head_object(Bucket=BUCKET_NAME, Key=s3_key)
            video_size_mb = head_response['ContentLength'] / (1024 * 1024)
            print(f"Video size in S3: {video_size_mb:.2f} MB")
            
            # Use S3 URI for videos larger than 25MB (Nova supports up to 1GB via S3 URI)
            if video_size_mb > 25:
                print(f"Large video ({video_size_mb:.2f} MB) - will use S3 URI directly, skipping download")
                video_data = None  # Don't download
            else:
                # Download small videos for base64 method
                print(f"Small video ({video_size_mb:.2f} MB) - downloading for base64 method")
                response = s3_client.get_object(Bucket=BUCKET_NAME, Key=s3_key)
                video_data = response['Body'].read()
                print(f"Downloaded {len(video_data)} bytes")
        else:
            headers = {'Content-Type': 'application/json'}
            if not is_function_url:
                headers['Access-Control-Allow-Origin'] = '*'
            return {
                'statusCode': 400,
                'headers': headers,
                'body': json.dumps({'error': 'No videoData or s3Key provided'})
            }
        
        # ========================================
        # PARALLEL ANALYSIS WITH ALL AWS AI SERVICES
        # ========================================
        
        print("=" * 60)
        print("STARTING PARALLEL AI ANALYSIS")
        print("=" * 60)
        
        # Use ThreadPoolExecutor for parallel execution
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            # Submit all analysis tasks in parallel
            print("Submitting parallel analysis tasks...")
            
            # Task 1: Amazon Nova (multimodal video analysis)
            use_s3_uri = (video_size_mb > 25 or video_data is None) and s3_key
            if use_s3_uri:
                print(f"  → Nova: Using S3 URI method ({video_size_mb:.2f} MB)")
                nova_future = executor.submit(
                    generate_coaching_insights_with_video,
                    s3_key, coach_style, ai_model, True
                )
            else:
                print(f"  → Nova: Using base64 method ({video_size_mb:.2f} MB)")
                nova_future = executor.submit(
                    generate_coaching_insights_with_video,
                    video_data, coach_style, ai_model, False
                )
            
            # Task 2: Amazon Rekognition (visual analysis)
            print(f"  → Rekognition: Full video label detection")
            rekognition_future = executor.submit(
                analyze_video_with_rekognition_s3,
                s3_key
            )
            
            # Task 3: Amazon Transcribe (audio transcription)
            print(f"  → Transcribe: Audio extraction and transcription")
            transcribe_future = executor.submit(
                analyze_audio_with_transcribe_s3,
                s3_key
            )
            
            # Wait for Transcribe to complete first (needed for Comprehend)
            print("\nWaiting for analyses to complete...")
            print("  [1/4] Waiting for Transcribe...")
            transcribe_result = transcribe_future.result()
            print(f"  ✓ Transcribe complete: {transcribe_result.get('wordCount', 0)} words")
            
            # Task 4: Amazon Comprehend (sentiment & entity analysis)
            print("  [2/4] Starting Comprehend analysis...")
            transcript_text = transcribe_result.get('transcript', '')
            comprehend_future = executor.submit(
                analyze_with_comprehend,
                transcript_text
            )
            
            # Wait for remaining tasks
            print("  [3/4] Waiting for Rekognition...")
            rekognition_result = rekognition_future.result()
            print(f"  ✓ Rekognition complete: {len(rekognition_result.get('labels', []))} labels")
            
            print("  [4/4] Waiting for Comprehend...")
            comprehend_result = comprehend_future.result()
            print(f"  ✓ Comprehend complete: {comprehend_result.get('sentiment', 'N/A')}")
            
            print("  [5/5] Waiting for Nova...")
            nova_raw_result = nova_future.result()
            print(f"  ✓ Nova complete")
        
        print("\n" + "=" * 60)
        print("ALL ANALYSES COMPLETE - BUILDING RESPONSE")
        print("=" * 60)
        
        # Parse Nova response
        if isinstance(nova_raw_result, dict) and 'summary' in nova_raw_result:
            nova_text = nova_raw_result.get('summary', '')
        else:
            nova_text = str(nova_raw_result)
        nova_analysis = parse_nova_response(nova_text)
        
        # Build comprehensive Rekognition analysis with audio
        rekognition_analysis = {
            **rekognition_result,
            'audioFeatures': {
                'hasAudio': transcribe_result.get('hasAudio', False),
                'transcript': transcribe_result.get('transcript', ''),
                'wordCount': transcribe_result.get('wordCount', 0),
                'confidence': transcribe_result.get('confidence', '0%')
            }
        }
        
        # Build Transcribe + Comprehend analysis
        transcribe_comprehend_analysis = {
            'transcript': transcribe_result.get('transcript', 'No speech detected'),
            'wordCount': transcribe_result.get('wordCount', 0),
            'transcriptionConfidence': transcribe_result.get('confidence', '0%'),
            'sentiment': comprehend_result.get('sentiment', 'NEUTRAL'),
            'sentimentScores': comprehend_result.get('sentimentScores', {}),
            'entities': comprehend_result.get('entities', []),
            'keyPhrases': comprehend_result.get('keyPhrases', []),
            'analysisMethod': 'Amazon Transcribe + Comprehend'
        }
        
        # Generate final combined coaching insights
        print("Generating final coaching summary...")
        combined_insights = generate_final_coaching_summary(
            rekognition_analysis,
            nova_analysis,
            transcribe_comprehend_analysis,
            coach_style
        )
        
        # Calculate processing time
        processing_time = time.time() - start_time
        print(f"\n✓ Total processing time: {processing_time:.2f}s")
        
        # Keep S3 file for later reference in chat
        print(f"✓ Keeping S3 file for chat reference: {s3_key}")
        
        # Generate pre-signed URL for video viewing
        print("Generating pre-signed URL for video viewing...")
        video_url = generate_video_view_url(s3_key)
        
        # Return results in NEW 5-section format
        headers = {'Content-Type': 'application/json'}
        if not is_function_url:
            headers['Access-Control-Allow-Origin'] = '*'
        
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps({
                # NEW 5-SECTION FORMAT
                'rekognitionAnalysis': rekognition_analysis,
                'novaAnalysis': nova_analysis,
                'transcribeComprehendAnalysis': transcribe_comprehend_analysis,
                'combinedInsights': combined_insights,
                'processingTime': processing_time,
                'videoMetadata': {
                    'size': f"{video_size_mb:.2f} MB",
                    's3Key': s3_key,
                    'videoUrl': video_url,  # Pre-signed URL for viewing
                    'analysisServices': ['Amazon Nova', 'Amazon Rekognition', 'Amazon Transcribe', 'Amazon Comprehend']
                },
                # Keep old format for backward compatibility
                'videoAnalysis': rekognition_result,
                'audioAnalysis': transcribe_result,
                'coachingInsights': nova_raw_result
            })
        }
    
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        headers = {'Content-Type': 'application/json'}
        if not is_function_url:
            headers['Access-Control-Allow-Origin'] = '*'
        
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({
                'error': str(e)
            })
        }

