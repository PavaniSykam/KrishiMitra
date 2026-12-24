import { useState } from 'react'
import { AlertCircle, Send } from 'lucide-react'
import { useLanguage } from '../../contexts/LanguageContext'
import VoiceInput from '../voice/VoiceInput'

export default function ChatInput({
  value,
  onChange,
  onSend,
  onVoiceStatusChange,
  disabled = false,
}) {
  const { t } = useLanguage()
  const [voiceError, setVoiceError] = useState('')
  const [isVoiceSupported, setIsVoiceSupported] = useState(true)

  const handleSubmit = (event) => {
    event.preventDefault()
    if (!value.trim() || disabled) return
    onSend(value.trim())
  }

  return (
    <div className="border-t border-[#E5E7E0] bg-white px-3 sm:px-5 py-3">
      {(!isVoiceSupported || voiceError) && (
        <div className="mb-2 flex items-center gap-2 rounded-lg border border-[#D97706]/30 bg-[#FFFBEB] px-3 py-1.5 text-xs font-medium text-[#92400e]">
          <AlertCircle className="h-3.5 w-3.5 shrink-0 text-[#D97706]" />
          <span>{voiceError || t.chatbot.voiceUnsupported}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="flex items-center gap-2">
        <VoiceInput
          onTranscript={(transcript) => {
            onChange(transcript)
            setVoiceError('')
          }}
          onStatusChange={(status, supported) => {
            setIsVoiceSupported(supported)
            if (onVoiceStatusChange) onVoiceStatusChange(status, supported)
          }}
          onError={(err) => setVoiceError(err)}
          disabled={disabled}
        />

        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={t.chatbot.placeholder}
          disabled={disabled}
          className="flex-1 h-11 rounded-xl border border-[#E5E7EB] bg-[#F8FAF7] px-4 text-sm text-gray-900 placeholder:text-gray-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#166534]/30 focus:border-[#166534] disabled:opacity-60"
        />

        <button
          type="submit"
          disabled={disabled || !value.trim()}
          className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-4 sm:px-5 text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          aria-label={t.chatbot.send}
        >
          <Send className="h-4 w-4" />
          <span className="hidden sm:inline">{t.chatbot.send}</span>
        </button>
      </form>
    </div>
  )
}
