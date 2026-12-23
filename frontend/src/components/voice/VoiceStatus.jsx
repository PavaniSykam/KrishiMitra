import { Loader2, Mic, MicOff } from 'lucide-react'
import { useLanguage } from '../../contexts/LanguageContext'

export default function VoiceStatus({ status = 'ready', isSupported = true, className = '' }) {
  const { t } = useLanguage()

  if (!isSupported) {
    return (
      <span
        className={`inline-flex items-center gap-1.5 rounded-full border border-[#E5E7EB] bg-gray-50 px-3 py-1 text-xs font-medium text-gray-600 ${className}`}
      >
        <MicOff className="h-3.5 w-3.5" />
        {t.voice.unsupported}
      </span>
    )
  }

  if (status === 'listening') {
    return (
      <span
        className={`inline-flex items-center gap-1.5 rounded-full border border-[#D97706]/40 bg-[#FFFBEB] px-3 py-1 text-xs font-semibold text-[#92400e] ${className}`}
      >
        <span className="h-2 w-2 rounded-full bg-[#D97706] animate-pulse" />
        {t.voice.listening}
      </span>
    )
  }

  if (status === 'transcribing') {
    return (
      <span
        className={`inline-flex items-center gap-1.5 rounded-full border border-[#166534]/30 bg-[#F0FDF4] px-3 py-1 text-xs font-semibold text-[#166534] ${className}`}
      >
        <Loader2 className="h-3.5 w-3.5 animate-spin" />
        {t.voice.transcribing}
      </span>
    )
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border border-[#E5E7EB] bg-[#F8FAF7] px-3 py-1 text-xs font-medium text-gray-700 ${className}`}
    >
      <Mic className="h-3.5 w-3.5 text-[#166534]" />
      {t.voice.ready}
    </span>
  )
}
