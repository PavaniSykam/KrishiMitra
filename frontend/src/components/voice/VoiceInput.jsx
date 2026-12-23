import { useEffect } from 'react'
import { Mic, MicOff, Square } from 'lucide-react'
import { useLanguage } from '../../contexts/LanguageContext'
import { useVoiceInput } from '../../hooks/useVoiceInput'

export default function VoiceInput({
  onTranscript,
  onStatusChange,
  onError,
  disabled = false,
  size = 'md',
  className = '',
}) {
  const { language } = useLanguage()
  const { isSupported, status, isListening, error, startListening, stopListening } = useVoiceInput({
    language,
    onResult: (text, isFinal) => {
      if (onTranscript) onTranscript(text, isFinal)
    },
  })

  useEffect(() => {
    if (onStatusChange) onStatusChange(status, isSupported)
  }, [status, isSupported, onStatusChange])

  useEffect(() => {
    if (error && onError) onError(error)
  }, [error, onError])

  const sizeClass = size === 'sm' ? 'h-9 w-9' : 'h-11 w-11'

  const handleClick = () => {
    if (!isSupported) {
      if (onError) {
        onError(
          language === 'te'
            ? 'ఈ బ్రౌజర్‌లో వాయిస్ ఇన్‌పుట్ అందుబాటులో లేదు. దయచేసి టైప్ చేయండి.'
            : 'Voice input is not supported in this browser. Please type instead.'
        )
      }
      return
    }

    if (isListening) {
      stopListening()
    } else {
      startListening()
    }
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={disabled}
      title={
        !isSupported
          ? 'Voice input not supported in this browser'
          : isListening
            ? 'Stop listening'
            : 'Start voice input'
      }
      aria-label={isListening ? 'Stop voice input' : 'Start voice input'}
      className={`inline-flex shrink-0 items-center justify-center rounded-xl border transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed ${sizeClass} ${
        isListening
          ? 'bg-[#D97706] border-[#D97706] text-white hover:bg-[#b45309]'
          : !isSupported
            ? 'bg-gray-100 border-[#E5E7EB] text-gray-400'
            : 'bg-white border-[#E5E7EB] text-[#166534] hover:bg-[#F0FDF4] hover:border-[#166534]/40'
      } ${className}`}
    >
      {!isSupported ? (
        <MicOff className="h-5 w-5" />
      ) : isListening ? (
        <Square className="h-4 w-4 fill-current" />
      ) : (
        <Mic className="h-5 w-5" />
      )}
    </button>
  )
}
