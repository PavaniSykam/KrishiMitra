import { useCallback, useEffect, useRef, useState } from 'react'
import {
  hasNativeVoice,
  isSpeechSynthesisSupported,
  selectPreferredVoice,
  synthesizeSpeech,
} from '../services/voiceService'

export function useSpeechOutput() {
  const [activeId, setActiveId] = useState(null)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const audioRef = useRef(null)
  const objectUrlRef = useRef(null)
  const abortRef = useRef(null)

  // Always supported because backend POST /tts provides audio/mpeg fallback.
  const isSupported = true

  const cleanupAudio = useCallback(() => {
    if (abortRef.current) {
      abortRef.current.abort()
      abortRef.current = null
    }
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.src = ''
      audioRef.current = null
    }
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current)
      objectUrlRef.current = null
    }
  }, [])

  const stop = useCallback(() => {
    if (isSpeechSynthesisSupported()) {
      window.speechSynthesis.cancel()
    }
    cleanupAudio()
    setIsSpeaking(false)
    setActiveId(null)
  }, [cleanupAudio])

  const playBackendTts = useCallback(
    async (text, id, language) => {
      const controller = new AbortController()
      abortRef.current = controller
      setIsSpeaking(true)
      setActiveId(id)

      try {
        const blob = await synthesizeSpeech(text, language, controller.signal)
        if (controller.signal.aborted) return

        const url = URL.createObjectURL(blob)
        objectUrlRef.current = url
        const audio = new Audio(url)
        audioRef.current = audio

        audio.onended = () => {
          cleanupAudio()
          setIsSpeaking(false)
          setActiveId(null)
        }
        audio.onerror = () => {
          cleanupAudio()
          setIsSpeaking(false)
          setActiveId(null)
        }

        await audio.play()
      } catch (err) {
        if (err?.name !== 'AbortError') {
          cleanupAudio()
          setIsSpeaking(false)
          setActiveId(null)
        }
      } finally {
        if (abortRef.current === controller) {
          abortRef.current = null
        }
      }
    },
    [cleanupAudio]
  )

  const speak = useCallback(
    (text, id = 'default', language = 'en') => {
      if (!text?.trim()) return false

      if (isSpeaking && activeId === id) {
        stop()
        return true
      }

      stop()

      const useNative =
        language !== 'te' && isSpeechSynthesisSupported() && hasNativeVoice(language)

      if (!useNative) {
        // Use backend gTTS for Telugu (or when browser has no native voice for the language).
        void playBackendTts(text, id, language)
        return true
      }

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
    [activeId, isSpeaking, playBackendTts, stop]
  )

  useEffect(() => {
    return () => {
      if (isSpeechSynthesisSupported()) {
        window.speechSynthesis.cancel()
      }
      cleanupAudio()
    }
  }, [cleanupAudio])

  return {
    isSupported,
    isSpeaking,
    activeId,
    speak,
    stop,
  }
}
