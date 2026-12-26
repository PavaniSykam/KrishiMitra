import { useCallback, useEffect, useState } from 'react'
import { isSpeechSynthesisSupported, selectPreferredVoice } from '../services/voiceService'

export function useSpeechOutput() {
  const [activeId, setActiveId] = useState(null)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const isSupported = isSpeechSynthesisSupported()

  const stop = useCallback(() => {
    if (isSupported) {
      window.speechSynthesis.cancel()
    }
    setIsSpeaking(false)
    setActiveId(null)
  }, [isSupported])

  const speak = useCallback(
    (text, id = 'default', language = 'en') => {
      if (!isSupported || !text?.trim()) return false

      if (isSpeaking && activeId === id) {
        stop()
        return true
      }

      window.speechSynthesis.cancel()

      const utterance = new SpeechSynthesisUtterance(text)
      const voice = selectPreferredVoice(language)
      if (voice) {
        utterance.voice = voice
        utterance.lang = voice.lang
      } else {
        utterance.lang = language === 'te' ? 'te-IN' : 'en-IN'
      }
      utterance.rate = 0.95

      utterance.onstart = () => {
        setIsSpeaking(true)
        setActiveId(id)
      }
      utterance.onend = () => {
        setIsSpeaking(false)
        setActiveId(null)
      }
      utterance.onerror = () => {
        setIsSpeaking(false)
        setActiveId(null)
      }

      window.speechSynthesis.speak(utterance)
      return true
    },
    [activeId, isSpeaking, isSupported, stop]
  )

  useEffect(() => {
    return () => {
      if (isSupported) {
        window.speechSynthesis.cancel()
      }
    }
  }, [isSupported])

  return {
    isSupported,
    isSpeaking,
    activeId,
    speak,
    stop,
  }
}
