import { useCallback, useEffect, useRef, useState } from 'react'
import {
  getSpeechLocale,
  getSpeechRecognitionConstructor,
  isSpeechRecognitionSupported,
} from '../services/voiceService'

export function useVoiceInput({ language = 'en', onResult } = {}) {
  const [status, setStatus] = useState('ready') // 'ready' | 'listening' | 'transcribing' | 'error'
  const [error, setError] = useState('')
  const recognitionRef = useRef(null)
  const onResultRef = useRef(onResult)

  useEffect(() => {
    onResultRef.current = onResult
  }, [onResult])

  const isSupported = isSpeechRecognitionSupported()

  const stopListening = useCallback(() => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop()
      } catch {
        // Ignore stop errors if already stopped
      }
    }
  }, [])

  const startListening = useCallback(() => {
    setError('')
    const Recognition = getSpeechRecognitionConstructor()
    if (!Recognition) {
      setStatus('error')
      setError(
        language === 'te'
          ? 'ఈ బ్రౌజర్‌లో వాయిస్ ఇన్‌పుట్ సపోర్ట్ లేదు. దయచేసి టైప్ చేయండి.'
          : 'Voice input is not supported in this browser. Please type your message.'
      )
      return
    }

    if (recognitionRef.current) {
      try {
        recognitionRef.current.abort()
      } catch {
        // Ignore abort errors
      }
    }

    const recognition = new Recognition()
    recognition.lang = getSpeechLocale(language)
    recognition.interimResults = true
    recognition.maxAlternatives = 1

    let finalTranscript = ''

    recognition.onstart = () => {
      setStatus('listening')
    }

    recognition.onresult = (event) => {
      setStatus('transcribing')
      let interim = ''
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const piece = event.results[i][0]?.transcript || ''
        if (event.results[i].isFinal) {
          finalTranscript += `${piece} `
        } else {
          interim += piece
        }
      }
      const combined = `${finalTranscript}${interim}`.trim()
      if (combined && onResultRef.current) {
        onResultRef.current(combined, Boolean(finalTranscript.trim()))
      }
    }

    recognition.onerror = (event) => {
      console.error('Speech recognition error:', event.error, event)
      const code = event.error

      if (code === 'not-allowed' || code === 'service-not-allowed') {
        setStatus('error')
        setError('Microphone permission denied. Allow mic access in your browser address bar.')
      } else if (code === 'no-speech') {
        setStatus('ready')
        setError('No speech detected. Check your microphone and try speaking again.')
      } else if (code === 'audio-capture') {
        setStatus('error')
        setError('No microphone found. Please connect a mic or type your input.')
      } else if (code === 'network') {
        setStatus('error')
        setError(
          'Speech service network error. Try Chrome/Edge, check internet/VPN, or type your input.'
        )
      } else if (code === 'language-not-supported') {
        setStatus('error')
        setError(
          'Selected voice language is not supported by this browser. Try English or type your input.'
        )
      } else {
        setStatus('error')
        setError(`Voice recognition error (${code || 'unknown'}). Please type your input instead.`)
      }
    }

    recognition.onend = () => {
      setStatus((prev) => (prev === 'error' ? 'error' : 'ready'))
      recognitionRef.current = null
    }

    recognitionRef.current = recognition
    try {
      recognition.start()
    } catch {
      setStatus('error')
      setError('Unable to start microphone right now.')
    }
  }, [language])

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort()
        } catch {
          // Ignore cleanup errors
        }
      }
    }
  }, [])

  return {
    isSupported,
    status,
    isListening: status === 'listening' || status === 'transcribing',
    error,
    startListening,
    stopListening,
    clearError: () => {
      setError('')
      setStatus('ready')
    },
  }
}
