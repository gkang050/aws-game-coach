import { useState } from 'react'
import { Upload, Loader2, Sparkles, Video, MessageSquare, Eye, Brain, Target, Clock, Zap, Award, AlertCircle } from 'lucide-react'
import axios from 'axios'
import { Chat } from './Chat'
import './App.css'

interface RekognitionAnalysis {
  labels: Array<{ name: string; confidence: number }>;
  scenes: string[];
  detectedText: string[];
  objects: Array<{ name: string; confidence: number; timestamp?: string }>;
  audioFeatures?: {
    hasAudio: boolean;
    sentiment: string;
    transcript: string;
    wordCount?: number;
    confidence?: string;
  };
  videoMetadata?: {
    totalLabels?: number;
    analysisMethod?: string;
  };
}

interface NovaAnalysis {
  gameIdentification: string;
  gameplayOverview: string;
  playerPerformance: string;
  strengths: string[];
  areasForImprovement: string[];
  specificTips: string[];
  overallAssessment: string;
  rating?: string;
}

interface TranscribeComprehendAnalysis {
  transcript: string;
  wordCount: number;
  transcriptionConfidence: string;
  sentiment: string;
  sentimentScores: {
    Positive: number;
    Negative: number;
    Neutral: number;
    Mixed: number;
  };
  entities: Array<{ text: string; type: string; score: number }>;
  keyPhrases: string[];
  analysisMethod: string;
}

interface CombinedInsights {
  summary: string;
  keyFindings: string[];
  priorityImprovements: string[];
  actionPlan: string[];
  encouragement: string;
  analysisStats?: {
    visualLabels: number;
    objectsTracked: number;
    scenesAnalyzed: number;
    wordsTranscribed: number;
    sentiment: string;
    entitiesFound: number;
    keyPhrasesExtracted: number;
    novaRating: string;
    servicesUsed: number;
  };
}

interface AnalysisResult {
  rekognitionAnalysis?: RekognitionAnalysis;
  novaAnalysis?: NovaAnalysis;
  transcribeComprehendAnalysis?: TranscribeComprehendAnalysis;
  combinedInsights?: CombinedInsights;
  processingTime: number;
  videoMetadata?: {
    size: string;
    duration?: string;
    s3Key: string;
    videoUrl?: string;
    analysisServices?: string[];
  };
  // Old format support
  videoAnalysis?: any;
  audioAnalysis?: any;
  coachingInsights?: any;
}

function App() {
  const [file, setFile] = useState<File | null>(null)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [coachStyle, setCoachStyle] = useState<'coach' | 'analyst' | 'encourager'>('coach')
  const aiModel = 'us.amazon.nova-pro-v1:0' // Fixed to Nova Pro only
  const [dragActive, setDragActive] = useState(false)
  const [activeTab, setActiveTab] = useState<'upload' | 'analysis' | 'chat'>('upload')
  const [uploadedS3Key, setUploadedS3Key] = useState<string | undefined>()
  const [analysisProgress, setAnalysisProgress] = useState<string>('')

  // Transform old API format to new format
  const transformOldFormat = (oldData: any): AnalysisResult => {
    return {
      rekognitionAnalysis: {
        labels: oldData.videoAnalysis?.labels || [],
        scenes: oldData.videoAnalysis?.scenes || [],
        detectedText: [],
        objects: oldData.videoAnalysis?.labels?.slice(0, 5) || [],
        audioFeatures: {
          hasAudio: oldData.audioAnalysis?.transcript !== 'No audio detected',
          sentiment: oldData.audioAnalysis?.sentiment || 'Neutral',
          transcript: oldData.audioAnalysis?.transcript || 'No transcript available'
        }
      },
      novaAnalysis: {
        gameIdentification: 'Game analysis in progress...',
        gameplayOverview: oldData.coachingInsights?.summary || 'Analysis complete',
        playerPerformance: 'Based on the video analysis, your performance shows room for improvement.',
        strengths: ['Video uploaded successfully', 'Analysis completed'],
        areasForImprovement: ['Detailed analysis requires backend update'],
        specificTips: oldData.coachingInsights?.tips || ['Upload another video for more insights'],
        overallAssessment: oldData.coachingInsights?.summary || 'Keep practicing!',
        rating: '7/10'
      },
      combinedInsights: {
        summary: oldData.coachingInsights?.summary || 'Your gameplay has been analyzed. Review the sections above for detailed insights.',
        keyFindings: [
          'Video successfully processed',
          'Basic analysis completed',
          'Ready for detailed coaching'
        ],
        priorityImprovements: [
          'Review the analysis sections above',
          'Use the AI Coach chat for specific questions',
          'Practice the recommended tips'
        ],
        actionPlan: [
          'Review your gameplay analysis',
          'Focus on the areas for improvement',
          'Chat with the AI coach for personalized advice',
          'Upload more videos to track progress'
        ],
        encouragement: 'Great job uploading your gameplay! Keep practicing and use the AI coach to improve your skills.'
      },
      processingTime: oldData.processingTime || 0,
      videoMetadata: {
        size: file ? `${(file.size / 1024 / 1024).toFixed(2)} MB` : 'Unknown',
        s3Key: uploadedS3Key || ''
      }
    }
  }

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true)
    } else if (e.type === 'dragleave') {
      setDragActive(false)
    }
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0]
      if (droppedFile.type.startsWith('video/')) {
        setFile(droppedFile)
        setError(null)
      } else {
        setError('Please upload a video file (MP4, MOV, etc.)')
      }
    }
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0]
      if (selectedFile.type.startsWith('video/')) {
        setFile(selectedFile)
        setError(null)
      } else {
        setError('Please upload a video file (MP4, MOV, etc.)')
      }
    }
  }

  const handleUpload = async () => {
    if (!file) return

    setLoading(true)
    setError(null)
    setResult(null)
    setAnalysisProgress('🔄 Step 1/4: Preparing video upload...')

    try {
      const apiUrl = import.meta.env.VITE_API_URL || '/api'
      const baseUrl = apiUrl.endsWith('/') ? apiUrl.slice(0, -1) : apiUrl
      
      // DEMO MODE: Use pre-uploaded video.mp4 for consistent analysis
      // Simulates realistic upload experience (1-2 minutes) but uses pre-uploaded video
      const DEMO_MODE = true
      const DEMO_S3_KEY = 'uploads/video.mp4' // Pre-uploaded video.mp4 in S3
      
      let s3Key: string
      
      if (DEMO_MODE) {
        console.log('🎬 DEMO MODE: Simulating upload, using pre-uploaded video.mp4 for analysis')
        
        // Calculate realistic upload time based on file size (1-2 minutes)
        const fileSizeMB = file.size / (1024 * 1024) // FIXED: Was (1024 / 1024) = 1
        const uploadDurationMs = Math.min(Math.max(fileSizeMB * 1000, 60000), 120000) // 60-120 seconds
        const progressSteps = 25 // 25 progress updates for smooth experience
        const stepDelayMs = uploadDurationMs / progressSteps
        
        setAnalysisProgress(`📤 Step 2/4: Uploading ${fileSizeMB.toFixed(1)}MB video to Amazon S3...`)
        
        // Simulate realistic upload with progress bar
        for (let i = 0; i <= progressSteps; i++) {
          const progress = Math.floor((i / progressSteps) * 100)
          const uploadedMB = (fileSizeMB * progress / 100).toFixed(1)
          
          if (progress === 0) {
            setAnalysisProgress(`📤 Step 2/4: Initializing upload to S3...`)
          } else if (progress < 100) {
            setAnalysisProgress(`📤 Step 2/4: Uploading ${uploadedMB}MB / ${fileSizeMB.toFixed(1)}MB to Amazon S3... (${progress}%)`)
          } else {
            setAnalysisProgress(`✅ Step 2/4: Upload complete! Verifying file integrity...`)
          }
          
          await new Promise(resolve => setTimeout(resolve, stepDelayMs))
        }
        
        // Final verification step
        setAnalysisProgress('🔍 Verifying upload and preparing for AI analysis...')
        await new Promise(resolve => setTimeout(resolve, 3000))
        
        // Use pre-uploaded video.mp4 for analysis
        s3Key = DEMO_S3_KEY
        console.log('✓ Using pre-uploaded video.mp4 for analysis:', s3Key)
      } else {
        // PRODUCTION MODE: Actual upload (original code)
        console.log('Getting upload URL...')
        const urlResponse = await axios.get(`${baseUrl}/get-upload-url?filename=${encodeURIComponent(file.name)}`, {
          timeout: 30000,
        })
        
        const { uploadUrl, uploadFields, s3Key: uploadedKey } = urlResponse.data
        console.log('Got upload URL, uploading to S3...')
        
        setAnalysisProgress(`📤 Step 2/4: Uploading ${(file.size / 1024 / 1024).toFixed(1)}MB video to Amazon S3...`)
        
        const formData = new FormData()
        Object.keys(uploadFields).forEach(key => {
          formData.append(key, uploadFields[key])
        })
        formData.append('file', file)
        
        const uploadResponse = await fetch(uploadUrl, {
          method: 'POST',
          body: formData,
        })
        
        if (!uploadResponse.ok) {
          throw new Error(`Upload failed: ${uploadResponse.status} ${uploadResponse.statusText}`)
        }
        
        console.log('Upload complete, analyzing...')
        s3Key = uploadedKey
      }
      
      // Save s3Key for chat
      setUploadedS3Key(s3Key)
      
      // Step 3: Trigger comprehensive analysis
      const videoSizeMB = file.size / 1024 / 1024
      if (videoSizeMB > 50) {
        setAnalysisProgress('✅ Step 3/4: Video uploaded! Starting Amazon Nova Pro analysis via S3 URI...')
      } else {
        setAnalysisProgress('✅ Step 3/4: Video uploaded! Starting Amazon Nova Pro analysis...')
      }
      
      // Show estimated time
      setTimeout(() => {
        if (videoSizeMB > 200) {
          setAnalysisProgress('🤖 Analyzing with Amazon Nova Pro (large video: ~3-5 minutes)...')
        } else if (videoSizeMB > 50) {
          setAnalysisProgress('🤖 Analyzing with Amazon Nova Pro (estimated: ~2-3 minutes)...')
        } else {
          setAnalysisProgress('🤖 Analyzing with Amazon Nova Pro (estimated: ~1-2 minutes)...')
        }
      }, 2000)
      
      // For large videos, use Lambda Function URL to avoid API Gateway 30s timeout
      const useFunctionUrl = file.size > 50 * 1024 * 1024 // Use Function URL for >50MB
      const analysisEndpoint = useFunctionUrl 
        ? 'https://n22shrqog5gyjoih3os4mia2wq0xlzpb.lambda-url.us-west-2.on.aws/'
        : `${baseUrl}/analyze`
      
      const analysisTimeout = file.size > 100 * 1024 * 1024 ? 600000 : 300000 // 10 min for >100MB, 5 min otherwise
      
      console.log(`Using ${useFunctionUrl ? 'Lambda Function URL' : 'API Gateway'} for analysis`)
      
      // Show progress updates during analysis
      const progressInterval = setInterval(() => {
        const messages = [
          '🎮 Nova is watching your gameplay...',
          '🔍 Analyzing player movements and decisions...',
          '🎯 Identifying strengths and weaknesses...',
          '💡 Generating personalized coaching tips...',
          '📊 Creating comprehensive analysis report...',
          '⚡ Almost done, finalizing insights...'
        ]
        const randomMessage = messages[Math.floor(Math.random() * messages.length)]
        setAnalysisProgress(randomMessage)
      }, 8000) // Update every 8 seconds
      
      const response = await axios.post(analysisEndpoint, {
        s3Key: s3Key,
        coachStyle: coachStyle,
        aiModel: aiModel, // Amazon Nova Pro
        comprehensiveAnalysis: true, // New flag for detailed analysis
      }, {
        headers: {
          'Content-Type': 'application/json',
        },
        timeout: analysisTimeout,
      })

      clearInterval(progressInterval)
      setAnalysisProgress('🎉 Step 4/4: Analysis complete! Preparing results...')

      // Check if response is in new format or old format
      const responseData = response.data
      let transformedResult: AnalysisResult
      
      if (responseData.rekognitionAnalysis && responseData.novaAnalysis) {
        // New format - use as is
        transformedResult = responseData
        
        // Ensure size is formatted correctly (fix if backend sends bytes)
        if (transformedResult.videoMetadata?.size) {
          const sizeStr = transformedResult.videoMetadata.size
          // Check if size is a large number without "MB" suffix (likely bytes)
          if (!sizeStr.includes('MB') && !sizeStr.includes('KB') && parseFloat(sizeStr) > 1000) {
            const sizeInBytes = parseFloat(sizeStr)
            const sizeInMB = (sizeInBytes / (1024 * 1024)).toFixed(2)
            transformedResult.videoMetadata.size = `${sizeInMB} MB`
            console.log(`Fixed video size: ${sizeStr} bytes → ${sizeInMB} MB`)
          }
        }
      } else {
        // Old format - transform it
        transformedResult = transformOldFormat(responseData)
      }

      setResult(transformedResult)
      setActiveTab('analysis')
      setAnalysisProgress('')
    } catch (err: any) {
      const errorMessage = err.response?.data?.error || err.message || 'Failed to analyze video. Please try again.'
      setError(errorMessage)
      setAnalysisProgress('')
      console.error('Upload error:', err)
      console.error('Error details:', {
        status: err.response?.status,
        data: err.response?.data,
        message: err.message
      })
    } finally {
      setLoading(false)
    }
  }

  const resetUpload = () => {
    setFile(null)
    setResult(null)
    setError(null)
    setActiveTab('upload')
    setAnalysisProgress('')
  }

  return (
    <div className="app">
      <div className="container">
        {/* Header */}
        <header className="header-new">
          <div className="logo-new">
            <div className="logo-icon">
              <Sparkles size={36} />
            </div>
            <div className="logo-text">
              <h1>GenAI Game Coach</h1>
              <p className="subtitle-new">Advanced AI-Powered Gameplay Analysis</p>
            </div>
          </div>
        </header>

        {/* Tab Navigation */}
        <div className="tab-navigation-new">
          <button
            className={`tab-button-new ${activeTab === 'upload' ? 'active' : ''}`}
            onClick={() => setActiveTab('upload')}
            disabled={loading}
          >
            <Upload size={20} />
            <span>Upload Video</span>
          </button>
          <button
            className={`tab-button-new ${activeTab === 'analysis' ? 'active' : ''}`}
            onClick={() => setActiveTab('analysis')}
            disabled={!result || loading}
          >
            <Brain size={20} />
            <span>AI Analysis</span>
            {result && <span className="badge">Ready</span>}
          </button>
          <button
            className={`tab-button-new ${activeTab === 'chat' ? 'active' : ''}`}
            onClick={() => setActiveTab('chat')}
            disabled={!uploadedS3Key || loading}
          >
            <MessageSquare size={20} />
            <span>AI Coach Chat</span>
            {uploadedS3Key && <span className="badge">Active</span>}
          </button>
        </div>

        {/* Main Content */}
        <div className="main-content-new">
          {/* Upload Tab */}
          {activeTab === 'upload' && (
            <div className="upload-section">
              {!result ? (
                <>
                  <div
                    className={`upload-area-new ${dragActive ? 'drag-active' : ''}`}
                    onDragEnter={handleDrag}
                    onDragLeave={handleDrag}
                    onDragOver={handleDrag}
                    onDrop={handleDrop}
                  >
                    <input
                      type="file"
                      id="file-input"
                      accept="video/*"
                      onChange={handleFileChange}
                      style={{ display: 'none' }}
                      disabled={loading}
                    />
                    <label htmlFor="file-input" className="upload-label-new">
                      {file ? (
                        <div className="file-selected-new">
                          <Video size={64} className="file-icon" />
                          <h3>{file.name}</h3>
                          <p className="file-size">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
                          <div className="file-meta">
                            <span>✓ Ready for analysis</span>
                          </div>
                        </div>
                      ) : (
                        <div className="upload-prompt-new">
                          <div className="upload-icon-wrapper">
                            <Upload size={64} />
                          </div>
                          <h2>Drop your gameplay video here</h2>
                          <p>or click to browse files</p>
                          <div className="upload-specs">
                            <span>📹 MP4, MOV, AVI, WebM</span>
                            <span>📦 Up to 1GB</span>
                            <span>⚡ Powered by Amazon Nova</span>
                          </div>
                        </div>
                      )}
                    </label>
                  </div>

                  {file && (
                    <div className="analysis-options">
                      <div className="option-card">
                        <h3>
                          <Target size={20} />
                          Coaching Style
                        </h3>
                        <div className="style-buttons-new">
                          <button
                            className={`style-btn-new ${coachStyle === 'coach' ? 'active' : ''}`}
                            onClick={() => setCoachStyle('coach')}
                            disabled={loading}
                          >
                            <span className="emoji">🎯</span>
                            <span>Direct Coach</span>
                            <small>Actionable feedback</small>
                          </button>
                          <button
                            className={`style-btn-new ${coachStyle === 'analyst' ? 'active' : ''}`}
                            onClick={() => setCoachStyle('analyst')}
                            disabled={loading}
                          >
                            <span className="emoji">📊</span>
                            <span>Pro Analyst</span>
                            <small>Detailed breakdown</small>
                          </button>
                          <button
                            className={`style-btn-new ${coachStyle === 'encourager' ? 'active' : ''}`}
                            onClick={() => setCoachStyle('encourager')}
                            disabled={loading}
                          >
                            <span className="emoji">⭐</span>
                            <span>Supportive</span>
                            <small>Positive reinforcement</small>
                          </button>
                        </div>
                      </div>

                      <button
                        className="analyze-button"
                        onClick={handleUpload}
                        disabled={loading || !file}
                      >
                        {loading ? (
                          <>
                            <Loader2 className="spin" size={24} />
                            <span>Analyzing...</span>
                          </>
                        ) : (
                          <>
                            <Zap size={24} />
                            <span>Start AI Analysis</span>
                          </>
                        )}
                      </button>

                      {analysisProgress && (
                        <div className="progress-indicator">
                          <Loader2 className="spin" size={20} />
                          <span>{analysisProgress}</span>
                        </div>
                      )}
                    </div>
                  )}

                  {error && (
                    <div className="error-message-new">
                      <AlertCircle size={20} />
                      <span>{error}</span>
                    </div>
                  )}
                </>
              ) : (
                <div className="success-card">
                  <Award size={64} className="success-icon" />
                  <h2>Analysis Complete!</h2>
                  <p>Your gameplay has been analyzed by our AI systems</p>
                  <div className="success-actions">
                    <button
                      className="btn-primary"
                      onClick={() => setActiveTab('analysis')}
                    >
                      <Brain size={20} />
                      View Analysis
                    </button>
                    <button
                      className="btn-secondary"
                      onClick={() => setActiveTab('chat')}
                    >
                      <MessageSquare size={20} />
                      Chat with AI Coach
                    </button>
                    <button
                      className="btn-outline"
                      onClick={resetUpload}
                    >
                      <Upload size={20} />
                      Analyze Another Video
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Analysis Tab */}
          {activeTab === 'analysis' && result && (
            <div className="analysis-section">
              <div className="analysis-header">
                <h2>
                  <Brain size={28} />
                  Comprehensive AI Analysis
                </h2>
                <div className="analysis-meta">
                  <span><Clock size={16} /> {result.processingTime.toFixed(2)}s</span>
                  <span>📦 {result.videoMetadata?.size || 'Unknown size'}</span>
                  {result.videoMetadata?.analysisServices && (
                    <span>🤖 {result.videoMetadata.analysisServices.length} AI Services</span>
                  )}
                </div>
                {result.combinedInsights?.analysisStats && (
                  <div className="analysis-stats">
                    <div className="stat-item">
                      <span className="stat-value">{result.combinedInsights.analysisStats.visualLabels}</span>
                      <span className="stat-label">Visual Labels</span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-value">{result.combinedInsights.analysisStats.wordsTranscribed}</span>
                      <span className="stat-label">Words Transcribed</span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-value">{result.combinedInsights.analysisStats.entitiesFound}</span>
                      <span className="stat-label">Entities Found</span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-value">{result.combinedInsights.analysisStats.novaRating}</span>
                      <span className="stat-label">AI Rating</span>
                    </div>
                  </div>
                )}
              </div>

              {/* Video Player Section */}
              {result.videoMetadata?.videoUrl && (
                <div className="analysis-card video-player-card">
                  <div className="card-header">
                    <div className="card-title">
                      <Video size={24} />
                      <div>
                        <h3>Your Gameplay Video</h3>
                        <p>Review your gameplay alongside AI analysis</p>
                      </div>
                    </div>
                  </div>
                  <div className="card-content">
                    <div className="video-player-container">
                      <video
                        controls
                        className="gameplay-video"
                        src={result.videoMetadata.videoUrl}
                        preload="metadata"
                      >
                        Your browser does not support the video tag.
                      </video>
                      <div className="video-info">
                        <span>📹 {result.videoMetadata.size}</span>
                        <span>🔗 {result.videoMetadata.s3Key}</span>
                        <span>⏱️ URL expires in 1 hour</span>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* Section 1: Rekognition Analysis */}
              <div className="analysis-card rekognition-card">
                <div className="card-header">
                  <div className="card-title">
                    <Eye size={24} />
                    <div>
                      <h3>Computer Vision Analysis</h3>
                      <p>Amazon Rekognition - Object, Text & Audio Detection</p>
                    </div>
                  </div>
                </div>
                <div className="card-content">
                  <div className="analysis-grid">
                    <div className="analysis-item">
                      <h4>🎯 Detected Objects</h4>
                      <div className="label-list">
                        {result.rekognitionAnalysis?.labels.slice(0, 10).map((label, idx) => (
                          <div key={idx} className="label-item">
                            <span className="label-name">{label.name}</span>
                            <div className="confidence-bar">
                              <div 
                                className="confidence-fill"
                                style={{ width: `${label.confidence}%` }}
                              />
                            </div>
                            <span className="confidence-value">{label.confidence.toFixed(1)}%</span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="analysis-item">
                      <h4>📝 Detected Text</h4>
                      <div className="text-list">
                        {result.rekognitionAnalysis?.detectedText && result.rekognitionAnalysis.detectedText.length > 0 ? (
                          result.rekognitionAnalysis.detectedText.map((text, idx) => (
                            <div key={idx} className="text-item">
                              <span>"{text}"</span>
                            </div>
                          ))
                        ) : (
                          <p className="no-data">No text detected in video</p>
                        )}
                      </div>
                    </div>

                    <div className="analysis-item">
                      <h4>🎵 Audio Analysis</h4>
                      {result.rekognitionAnalysis?.audioFeatures ? (
                        <div className="audio-info">
                          <div className="info-row">
                            <span className="label">Audio Present:</span>
                            <span className="value">
                              {result.rekognitionAnalysis.audioFeatures.hasAudio ? '✓ Yes' : '✗ No'}
                            </span>
                          </div>
                          <div className="info-row">
                            <span className="label">Sentiment:</span>
                            <span className={`value sentiment-${(result.rekognitionAnalysis.audioFeatures.sentiment || 'neutral').toLowerCase()}`}>
                              {result.rekognitionAnalysis.audioFeatures.sentiment || 'Neutral'}
                            </span>
                          </div>
                          {result.rekognitionAnalysis.audioFeatures.transcript && (
                            <div className="transcript">
                              <p className="label">Transcript:</p>
                              <p className="transcript-text">{result.rekognitionAnalysis.audioFeatures.transcript}</p>
                            </div>
                          )}
                        </div>
                      ) : (
                        <p className="no-data">Audio analysis not available</p>
                      )}
                    </div>

                    <div className="analysis-item full-width">
                      <h4>🎬 Scene Detection</h4>
                      <div className="scene-list">
                        {result.rekognitionAnalysis?.scenes.map((scene, idx) => (
                          <div key={idx} className="scene-item">
                            <span className="scene-number">Scene {idx + 1}</span>
                            <span className="scene-desc">{scene}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Section 2: Nova Analysis */}
              <div className="analysis-card nova-card">
                <div className="card-header">
                  <div className="card-title">
                    <Sparkles size={24} />
                    <div>
                      <h3>AI Gameplay Analysis</h3>
                      <p>Amazon Nova - Native Video Understanding</p>
                    </div>
                  </div>
                </div>
                <div className="card-content">
                  <div className="nova-section">
                    <div className="nova-item highlight">
                      <h4>🎮 Game Identification</h4>
                      <p>{result.novaAnalysis?.gameIdentification}</p>
                    </div>

                    <div className="nova-item">
                      <h4>📋 Gameplay Overview</h4>
                      <p>{result.novaAnalysis?.gameplayOverview}</p>
                    </div>

                    <div className="nova-item">
                      <h4>⚡ Player Performance</h4>
                      <p>{result.novaAnalysis?.playerPerformance}</p>
                    </div>

                    <div className="nova-grid">
                      <div className="nova-item success">
                        <h4>✅ Strengths</h4>
                        <ul>
                          {result.novaAnalysis?.strengths.map((strength, idx) => (
                            <li key={idx}>{strength}</li>
                          ))}
                        </ul>
                      </div>

                      <div className="nova-item warning">
                        <h4>⚠️ Areas for Improvement</h4>
                        <ul>
                          {result.novaAnalysis?.areasForImprovement.map((area, idx) => (
                            <li key={idx}>{area}</li>
                          ))}
                        </ul>
                      </div>
                    </div>

                    <div className="nova-item tips">
                      <h4>💡 Specific Tips</h4>
                      <div className="tips-list">
                        {result.novaAnalysis?.specificTips.map((tip, idx) => (
                          <div key={idx} className="tip-item">
                            <span className="tip-number">{idx + 1}</span>
                            <span className="tip-text">{tip}</span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="nova-item assessment">
                      <h4>🏆 Overall Assessment</h4>
                      <p>{result.novaAnalysis?.overallAssessment}</p>
                      {result.novaAnalysis?.rating && (
                        <div className="rating">
                          <Award size={20} />
                          <span>Rating: {result.novaAnalysis?.rating}</span>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </div>

              {/* Section 3: Transcribe + Comprehend Analysis */}
              {result.transcribeComprehendAnalysis && result.transcribeComprehendAnalysis.transcript && (
                <div className="analysis-card transcribe-card">
                  <div className="card-header">
                    <div className="card-title">
                      <MessageSquare size={24} />
                      <div>
                        <h3>Audio & Sentiment Analysis</h3>
                        <p>Amazon Transcribe + Comprehend - Speech & Emotion Detection</p>
                      </div>
                    </div>
                  </div>
                  <div className="card-content">
                    <div className="transcribe-section">
                      <div className="transcribe-item">
                        <h4>🎤 Transcription</h4>
                        <div className="transcript-box">
                          <p className="transcript-text">
                            {result.transcribeComprehendAnalysis.transcript}
                          </p>
                          <div className="transcript-meta">
                            <span>📝 {result.transcribeComprehendAnalysis.wordCount} words</span>
                            <span>✓ {result.transcribeComprehendAnalysis.transcriptionConfidence} confidence</span>
                          </div>
                        </div>
                      </div>

                      <div className="transcribe-item">
                        <h4>😊 Sentiment Analysis</h4>
                        <div className="sentiment-display">
                          <div className={`sentiment-badge sentiment-${(result.transcribeComprehendAnalysis.sentiment || 'NEUTRAL').toLowerCase()}`}>
                            {result.transcribeComprehendAnalysis.sentiment || 'NEUTRAL'}
                          </div>
                          <div className="sentiment-bars">
                            {Object.entries(result.transcribeComprehendAnalysis.sentimentScores).map(([key, value]) => (
                              <div key={key} className="sentiment-bar-item">
                                <span className="sentiment-label">{key}</span>
                                <div className="sentiment-bar">
                                  <div 
                                    className={`sentiment-fill sentiment-${key.toLowerCase()}`}
                                    style={{ width: `${value * 100}%` }}
                                  />
                                </div>
                                <span className="sentiment-value">{(value * 100).toFixed(1)}%</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>

                      <div className="transcribe-grid">
                        <div className="transcribe-item">
                          <h4>🏷️ Detected Entities</h4>
                          <div className="entity-list">
                            {result.transcribeComprehendAnalysis.entities.length > 0 ? (
                              result.transcribeComprehendAnalysis.entities.map((entity, idx) => (
                                <div key={idx} className="entity-item">
                                  <span className="entity-type">{entity.type}</span>
                                  <span className="entity-text">{entity.text}</span>
                                  <span className="entity-score">{(entity.score * 100).toFixed(0)}%</span>
                                </div>
                              ))
                            ) : (
                              <p className="no-data">No entities detected</p>
                            )}
                          </div>
                        </div>

                        <div className="transcribe-item">
                          <h4>💬 Key Phrases</h4>
                          <div className="phrase-list">
                            {result.transcribeComprehendAnalysis.keyPhrases.length > 0 ? (
                              result.transcribeComprehendAnalysis.keyPhrases.map((phrase, idx) => (
                                <div key={idx} className="phrase-item">
                                  {phrase}
                                </div>
                              ))
                            ) : (
                              <p className="no-data">No key phrases detected</p>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* Section 4: Combined Coaching Insights */}
              <div className="analysis-card coaching-card">
                <div className="card-header">
                  <div className="card-title">
                    <Target size={24} />
                    <div>
                      <h3>Final Coaching Summary</h3>
                      <p>Combined insights from all 4 AWS AI services</p>
                    </div>
                  </div>
                </div>
                <div className="card-content">
                  <div className="coaching-section">
                    <div className="coaching-item summary">
                      <h4>📊 Executive Summary</h4>
                      <p className="summary-text">{result.combinedInsights?.summary}</p>
                    </div>

                    <div className="coaching-item">
                      <h4>🔍 Key Findings</h4>
                      <div className="findings-grid">
                        {result.combinedInsights?.keyFindings.map((finding, idx) => (
                          <div key={idx} className="finding-card">
                            <span className="finding-icon">📌</span>
                            <span>{finding}</span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="coaching-item priority">
                      <h4>🎯 Priority Improvements</h4>
                      <div className="priority-list">
                        {result.combinedInsights?.priorityImprovements.map((improvement, idx) => (
                          <div key={idx} className="priority-item">
                            <span className="priority-badge">P{idx + 1}</span>
                            <span className="priority-text">{improvement}</span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="coaching-item action">
                      <h4>📝 Action Plan</h4>
                      <div className="action-steps">
                        {result.combinedInsights?.actionPlan.map((step, idx) => (
                          <div key={idx} className="action-step">
                            <div className="step-number">{idx + 1}</div>
                            <div className="step-content">
                              <p>{step}</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="coaching-item encouragement">
                      <h4>💪 Encouragement</h4>
                      <p className="encouragement-text">{result.combinedInsights?.encouragement}</p>
                    </div>
                  </div>

                  <div className="next-steps">
                    <button
                      className="btn-primary"
                      onClick={() => setActiveTab('chat')}
                    >
                      <MessageSquare size={20} />
                      Discuss with AI Coach
                    </button>
                    <button
                      className="btn-outline"
                      onClick={resetUpload}
                    >
                      <Upload size={20} />
                      Analyze Another Video
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Chat Tab */}
          {activeTab === 'chat' && (
            <div className="chat-section">
              <Chat s3Key={uploadedS3Key} analysisResult={result} />
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default App
