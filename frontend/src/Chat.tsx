import { useState, useRef, useEffect } from 'react'
import { Send, Bot, User, Loader2, Target, TrendingUp, Zap, BookOpen, Users, Trophy, Clock, Lightbulb } from 'lucide-react'
import axios from 'axios'
import './Chat.css'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
}

interface ChatProps {
  s3Key?: string
  analysisResult?: any
}

interface QuickAction {
  icon: any
  label: string
  prompt: string
  category: string
}

export function Chat({ s3Key, analysisResult }: ChatProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sessionId, setSessionId] = useState<string>('')
  const [showQuickActions, setShowQuickActions] = useState(true)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // Comprehensive coaching use-cases
  const quickActions: QuickAction[] = [
    // Performance Analysis
    { icon: Target, label: 'Analyze My Performance', prompt: 'Can you give me a detailed analysis of my overall performance in the video?', category: 'Analysis' },
    { icon: TrendingUp, label: 'What Should I Improve First?', prompt: 'Based on my gameplay, what is the #1 thing I should focus on improving?', category: 'Analysis' },
    { icon: Trophy, label: 'Rate My Skills', prompt: 'Rate my skills in different areas (aim, positioning, decision-making, etc.) and explain each rating.', category: 'Analysis' },
    
    // Specific Skills
    { icon: Zap, label: 'Improve My Aim', prompt: 'Give me specific drills and exercises to improve my aim and accuracy.', category: 'Skills' },
    { icon: Users, label: 'Better Positioning', prompt: 'How can I improve my positioning and map awareness? Give me specific tips.', category: 'Skills' },
    { icon: Lightbulb, label: 'Decision Making Tips', prompt: 'Help me make better decisions in combat situations. What should I consider?', category: 'Skills' },
    
    // Strategy & Tactics
    { icon: BookOpen, label: 'Game-Specific Strategy', prompt: 'What are the best strategies for this specific game? What should I know?', category: 'Strategy' },
    { icon: Target, label: 'Loadout Recommendations', prompt: 'Based on my playstyle, what loadout or equipment should I use?', category: 'Strategy' },
    { icon: Trophy, label: 'Competitive Tips', prompt: 'Give me tips to play more competitively and win more matches.', category: 'Strategy' },
    
    // Training & Practice
    { icon: Clock, label: 'Create Training Plan', prompt: 'Create a 30-day training plan to help me improve systematically.', category: 'Training' },
    { icon: Zap, label: 'Daily Practice Routine', prompt: 'What should my daily practice routine look like? Give me a structured plan.', category: 'Training' },
    { icon: TrendingUp, label: 'Track My Progress', prompt: 'How can I track my improvement over time? What metrics should I focus on?', category: 'Training' },
    
    // Specific Moments
    { icon: Clock, label: 'Analyze Specific Moment', prompt: 'Can you analyze what happened at [timestamp] in my video and what I could have done differently?', category: 'Moments' },
    { icon: Target, label: 'Best Plays Analysis', prompt: 'What were my best plays in the video? What did I do right?', category: 'Moments' },
    { icon: Lightbulb, label: 'Mistakes Breakdown', prompt: 'What were my biggest mistakes? Help me understand what went wrong.', category: 'Moments' },
    
    // Mental Game
    { icon: Trophy, label: 'Confidence Building', prompt: 'How can I build more confidence in my gameplay? What mindset should I have?', category: 'Mental' },
    { icon: Zap, label: 'Handle Pressure', prompt: 'Give me tips on staying calm and performing well under pressure.', category: 'Mental' },
    { icon: TrendingUp, label: 'Overcome Plateaus', prompt: 'I feel stuck at my current skill level. How can I break through and improve?', category: 'Mental' },
  ]

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  useEffect(() => {
    // Add welcome message with context
    if (messages.length === 0) {
      let welcomeContent = "Hi! I'm your AI Game Coach powered by AWS Bedrock. "
      
      if (s3Key && analysisResult) {
        welcomeContent += `I've analyzed your ${analysisResult.videoMetadata?.size || 'video'} gameplay. `
        welcomeContent += "I can help you with:\n\n"
        welcomeContent += "🎯 **Performance Analysis** - Detailed breakdown of your skills\n"
        welcomeContent += "⚡ **Skill Improvement** - Specific drills and exercises\n"
        welcomeContent += "📊 **Strategy & Tactics** - Game-specific advice\n"
        welcomeContent += "🏆 **Training Plans** - Structured improvement roadmap\n"
        welcomeContent += "🎬 **Moment Analysis** - Review specific plays\n"
        welcomeContent += "💪 **Mental Game** - Confidence and mindset coaching\n\n"
        welcomeContent += "Click any quick action below or ask me anything!"
      } else if (s3Key) {
        welcomeContent += "I see you've uploaded a video. Feel free to ask me questions about your gameplay!"
      } else {
        welcomeContent += "Upload a video to get started, or ask me general gaming questions!"
      }
      
      const welcomeMsg: Message = {
        id: '0',
        role: 'assistant',
        content: welcomeContent,
        timestamp: new Date()
      }
      setMessages([welcomeMsg])
    }
  }, [s3Key, analysisResult])

  const handleSend = async () => {
    if (!input.trim() || loading) return

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
      timestamp: new Date()
    }

    setMessages(prev => [...prev, userMessage])
    setInput('')
    setLoading(true)

    try {
      const apiUrl = import.meta.env.VITE_API_URL || '/api'
      const baseUrl = apiUrl.endsWith('/') ? apiUrl.slice(0, -1) : apiUrl

      // If there's an s3Key, include it in the first message
      let messageText = input
      if (s3Key && messages.length === 1) {
        messageText = `I just uploaded a video (s3Key: ${s3Key}). ${input}`
      }

      const response = await axios.post(`${baseUrl}/chat`, {
        message: messageText,
        sessionId: sessionId || undefined
      }, {
        timeout: 60000
      })

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response.data.response,
        timestamp: new Date()
      }

      setMessages(prev => [...prev, assistantMessage])
      
      // Save session ID for continuity
      if (response.data.sessionId) {
        setSessionId(response.data.sessionId)
      }
    } catch (err: any) {
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `Sorry, I encountered an error: ${err.response?.data?.error || err.message}`,
        timestamp: new Date()
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setLoading(false)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleQuickAction = (prompt: string) => {
    setInput(prompt)
    setShowQuickActions(false)
    // Auto-send after a brief delay
    setTimeout(() => {
      if (prompt) {
        setInput(prompt)
        setTimeout(() => handleSend(), 100)
      }
    }, 100)
  }

  // Group quick actions by category
  const groupedActions = quickActions.reduce((acc, action) => {
    if (!acc[action.category]) {
      acc[action.category] = []
    }
    acc[action.category].push(action)
    return acc
  }, {} as Record<string, QuickAction[]>)

  return (
    <div className="chat-container">
      <div className="chat-header">
        <Bot className="chat-icon" />
        <div>
          <h3>AI Game Coach</h3>
          <p>Powered by Amazon Bedrock Agents</p>
        </div>
        {showQuickActions && messages.length > 0 && (
          <button 
            className="toggle-actions-btn"
            onClick={() => setShowQuickActions(!showQuickActions)}
          >
            {showQuickActions ? 'Hide' : 'Show'} Quick Actions
          </button>
        )}
      </div>

      {showQuickActions && messages.length > 0 && (
        <div className="quick-actions-panel">
          <h4>Quick Coaching Actions</h4>
          <div className="quick-actions-categories">
            {Object.entries(groupedActions).map(([category, actions]) => (
              <div key={category} className="action-category">
                <h5>{category}</h5>
                <div className="action-buttons">
                  {actions.map((action, idx) => {
                    const Icon = action.icon
                    return (
                      <button
                        key={idx}
                        className="quick-action-btn"
                        onClick={() => handleQuickAction(action.prompt)}
                        disabled={loading}
                      >
                        <Icon size={16} />
                        <span>{action.label}</span>
                      </button>
                    )
                  })}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="chat-messages">
        {messages.map(msg => (
          <div key={msg.id} className={`message ${msg.role}`}>
            <div className="message-icon">
              {msg.role === 'user' ? <User size={20} /> : <Bot size={20} />}
            </div>
            <div className="message-content">
              <div className="message-text" style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
              <div className="message-time">
                {msg.timestamp.toLocaleTimeString()}
              </div>
            </div>
          </div>
        ))}
        {loading && (
          <div className="message assistant">
            <div className="message-icon">
              <Bot size={20} />
            </div>
            <div className="message-content">
              <div className="message-text typing">
                <Loader2 className="spin" size={16} />
                Thinking...
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="chat-input-container">
        <textarea
          className="chat-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Ask about your gameplay, request tips, or get training drills..."
          rows={2}
          disabled={loading}
        />
        <button
          className="chat-send-button"
          onClick={handleSend}
          disabled={!input.trim() || loading}
        >
          <Send size={20} />
        </button>
      </div>
    </div>
  )
}

