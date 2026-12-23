import { useState } from 'react'
import { Globe } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { useLanguage } from '../contexts/LanguageContext'
import { STARTER_QUESTIONS, sendChatMessage } from '../services/chatService'
import { useSpeechOutput } from '../hooks/useSpeechOutput'
import ChatWindow from '../components/chatbot/ChatWindow'
import ChatInput from '../components/chatbot/ChatInput'
import VoiceStatus from '../components/voice/VoiceStatus'
import { useToast } from '../components/common/Toast'

export default function Chatbot() {
  const { user } = useAuth()
  const { language, t } = useLanguage()
  const { showToast } = useToast()
  const speech = useSpeechOutput()

  const [messages, setMessages] = useState([])
  const [inputValue, setInputValue] = useState('')
  const [isSending, setIsSending] = useState(false)
  const [voiceStatus, setVoiceStatus] = useState('ready')
  const [voiceSupported, setVoiceSupported] = useState(true)

  const handleSend = async (text) => {
    const clean = text.trim()
    if (!clean || isSending) return

    const userMsg = {
      id: `user-${Date.now()}`,
      role: 'user',
      text: clean,
      timestamp: new Date().toISOString(),
    }

    setMessages((prev) => [...prev, userMsg])
    setInputValue('')
    setIsSending(true)

    try {
      const reply = await sendChatMessage({
        question: clean,
        language,
        crop: user?.primaryCrops?.[0] || '',
      })
      setMessages((prev) => [...prev, reply])
    } catch (err) {
      showToast(err.message || 'Failed to get a response. Please try again.', 'error')
    } finally {
      setIsSending(false)
    }
  }

  return (
    <div className="h-[calc(100vh-9.5rem)] lg:h-[calc(100vh-8rem)] min-h-[480px] flex flex-col rounded-2xl border border-[#E5E7EB] bg-[#F8FAF7] overflow-hidden">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2.5 px-4 sm:px-6 py-3.5 bg-white border-b border-[#E5E7EB]">
        <div>
          <h1 className="text-lg font-bold text-gray-900">{t.chatbot.title}</h1>
          <p className="text-xs text-gray-500 hidden sm:block">{t.chatbot.subtitle}</p>
        </div>

        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-[#166534]/25 bg-[#F0FDF4] px-3 py-1 text-xs font-semibold text-[#166534]">
            <Globe className="h-3.5 w-3.5" />
            {t.chatbot.activeLang}
          </span>
          <VoiceStatus status={voiceStatus} isSupported={voiceSupported} />
        </div>
      </div>

      {/* Messages */}
      <ChatWindow
        messages={messages}
        isLoading={isSending}
        starterQuestions={STARTER_QUESTIONS[language] || STARTER_QUESTIONS.en}
        onSelectStarter={handleSend}
        speechState={{
          isSpeaking: speech.isSpeaking,
          activeId: speech.activeId,
          isSupported: speech.isSupported,
        }}
        onSpeak={speech.speak}
        onStop={speech.stop}
      />

      {/* Input */}
      <ChatInput
        value={inputValue}
        onChange={setInputValue}
        onSend={handleSend}
        onVoiceStatusChange={(status, supported) => {
          setVoiceStatus(status)
          setVoiceSupported(supported)
        }}
        disabled={isSending}
      />
    </div>
  )
}
