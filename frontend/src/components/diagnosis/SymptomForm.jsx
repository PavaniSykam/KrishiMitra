import { useState } from 'react'
import { useLanguage } from '../../contexts/LanguageContext'
import VoiceInput from '../voice/VoiceInput'
import VoiceStatus from '../voice/VoiceStatus'

export default function SymptomForm({ value, onChange, disabled = false }) {
  const { t } = useLanguage()
  const [voiceStatus, setVoiceStatus] = useState('ready')
  const [voiceSupported, setVoiceSupported] = useState(true)
  const [voiceError, setVoiceError] = useState('')

  const handleTranscript = (text) => {
    onChange(text)
    setVoiceError('')
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2 flex-wrap">
        <label htmlFor="symptoms-input" className="text-sm font-semibold text-gray-900">
          {t.diagnosis.symptomsLabel}
        </label>
        <VoiceStatus status={voiceStatus} isSupported={voiceSupported} />
      </div>

      <div className="flex items-start gap-2.5">
        <textarea
          id="symptoms-input"
          rows={3}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={t.diagnosis.symptomsPlaceholder}
          disabled={disabled}
          className="flex-1 rounded-xl border border-[#E5E7EB] bg-white px-3.5 py-2.5 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#166534]/30 focus:border-[#166534] resize-none disabled:bg-gray-50"
        />
        <VoiceInput
          onTranscript={handleTranscript}
          onStatusChange={(status, supported) => {
            setVoiceStatus(status)
            setVoiceSupported(supported)
          }}
          onError={(err) => setVoiceError(err)}
          disabled={disabled}
        />
      </div>

      {voiceError ? (
        <p className="text-xs font-medium text-[#92400e] bg-[#FFFBEB] border border-[#D97706]/30 rounded-lg px-3 py-1.5">
          {voiceError}
        </p>
      ) : (
        <p className="text-xs text-gray-500">{t.diagnosis.voiceFallback}</p>
      )}
    </div>
  )
}
