import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { Globe } from 'lucide-react'
import cardChatbotImg from '../assets/card-chatbot.png'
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
  const location = useLocation()
  const speech = useSpeechOutput()

  const [messages, setMessages] = useState([])
  const [inputValue, setInputValue] = useState('')
  const [diseaseContext, setDiseaseContext] = useState('')
  const [cropContext, setCropContext] = useState('')
  const [isSending, setIsSending] = useState(false)
  const [voiceStatus, setVoiceStatus] = useState('ready')
  const [voiceSupported, setVoiceSupported] = useState(true)

  useEffect(() => {
    const state = location.state
    if (state?.prefillQuestion) {
      setInputValue(state.prefillQuestion)
      setDiseaseContext(state.diseaseContext || '')
      setCropContext(state.crop || '')
    }
  }, [location.state])

  const starters = (STARTER_QUESTIONS[language] || STARTER_QUESTIONS.en).slice(0, 3)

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
        crop: cropContext || user?.primaryCrops?.[0] || '',
        diseaseContext,
      })
      setMessages((prev) => [...prev, reply])
    } catch (err) {
      showToast(
        err.message ||
          (language === 'te'
            ? 'సమాధానం పొందడంలో ఆలస్యం జరిగింది. దయచేసి మళ్లీ ప్రయత్నించండి.'
            : 'Response took too long or failed. Please try again.'),
        'error'
      )
    } finally {
      setIsSending(false)
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch lg:h-[calc(100vh-8rem)] lg:min-h-[500px]">
      {/* Left Panel: Bot Illustration & 3 Quick Prompts */}
      <aside className="lg:col-span-4 rounded-2xl border border-[#E6E2D3] bg-white/90 backdrop-blur-sm shadow-xs p-5 sm:p-6 flex flex-col justify-between gap-5">
        <div className="text-center">
          <img
            src={cardChatbotImg}
            alt={t.chatbot.title}
            className="w-32 h-32 object-contain mx-auto mb-3"
          />
          <h1 className="text-xl font-bold text-[#143A26]">
            {language === 'te' ? 'నమస్కారం రైతు!' : 'Hello Farmer!'}
          </h1>
          <p className="mt-1 text-sm text-gray-600">{t.chatbot.subtitle}</p>
        </div>

        <div className="space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">
            {t.chatbot.starterHeading}
          </p>
          {starters.map((prompt, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => handleSend(prompt)}
              disabled={isSending}
              className="w-full rounded-xl border border-[#E6E2D3] bg-[#F8F6EE] px-3.5 py-2.5 text-left text-xs sm:text-sm font-medium text-gray-800 hover:border-[#1B4332]/40 hover:bg-[#E9F2EC] transition-colors duration-150 cursor-pointer disabled:opacity-50"
            >
              {prompt}
            </button>
          ))}
        </div>
      </aside>

      {/* Right Panel: Chat Conversation */}
      <div className="lg:col-span-8 h-[520px] lg:h-full flex flex-col rounded-2xl border border-[#E6E2D3] bg-[#F8F6EE]/85 backdrop-blur-sm shadow-xs overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 px-4 sm:px-5 py-3 bg-white/90 backdrop-blur-sm border-b border-[#E6E2D3]">
          <h2 className="text-base font-bold text-[#143A26]">{t.chatbot.title}</h2>
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#143A26]/15 bg-[#E9F2EC] px-3 py-1 text-xs font-semibold text-[#143A26]">
              <Globe className="h-3.5 w-3.5" />
              {t.chatbot.activeLang}
            </span>
            <VoiceStatus status={voiceStatus} isSupported={voiceSupported} />
          </div>
        </div>

        <ChatWindow
          messages={messages}
          isLoading={isSending}
          starterQuestions={starters}
          onSelectStarter={handleSend}
          speechState={{
            isSpeaking: speech.isSpeaking,
            activeId: speech.activeId,
            isSupported: speech.isSupported,
          }}
          onSpeak={speech.speak}
          onStop={speech.stop}
        />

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
    </div>
  )
}
