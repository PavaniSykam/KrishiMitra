import { Square, Volume2, VolumeX } from 'lucide-react'
import { useLanguage } from '../../contexts/LanguageContext'

export default function SpeechOutput({
  text,
  messageId,
  isSpeaking,
  activeId,
  isSupported,
  onSpeak,
  onStop,
}) {
  const { language, t } = useLanguage()
  const isCurrent = isSpeaking && activeId === messageId

  if (!isSupported) {
    return (
      <span
        className="inline-flex items-center gap-1 text-xs text-gray-400"
        title="Speech playback not supported in this browser"
      >
        <VolumeX className="h-3.5 w-3.5" />
        Audio unavailable
      </span>
    )
  }

  return (
    <button
      type="button"
      onClick={() => (isCurrent ? onStop() : onSpeak(text, messageId, language))}
      className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors cursor-pointer ${
        isCurrent
          ? 'border-[#D97706]/50 bg-[#FFFBEB] text-[#92400e]'
          : 'border-[#E5E7EB] bg-[#F8FAF7] text-[#166534] hover:bg-[#DCFCE7]/50'
      }`}
      aria-label={isCurrent ? t.chatbot.stop : t.chatbot.play}
    >
      {isCurrent ? (
        <>
          <Square className="h-3 w-3 fill-current" />
          {t.chatbot.stop}
        </>
      ) : (
        <>
          <Volume2 className="h-3.5 w-3.5" />
          {t.chatbot.play}
        </>
      )}
    </button>
  )
}
