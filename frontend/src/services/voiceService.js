import { apiRequest } from './api'

/**
 * Browser Web Speech API helpers + backend transcription fallback (POST /transcribe).
 */

export function getSpeechRecognitionConstructor() {
  if (typeof window === 'undefined') return null
  return window.SpeechRecognition || window.webkitSpeechRecognition || null
}

export function isSpeechRecognitionSupported() {
  return Boolean(getSpeechRecognitionConstructor())
}

export function isSpeechSynthesisSupported() {
  return typeof window !== 'undefined' && 'speechSynthesis' in window
}

export function getSpeechLocale(language = 'en') {
  return language === 'te' ? 'te-IN' : 'en-IN'
}

export function hasNativeVoice(language = 'en') {
  if (!isSpeechSynthesisSupported()) return false
  const voices = window.speechSynthesis.getVoices()
  if (!voices.length) return false
  const prefix = language === 'te' ? 'te' : 'en'
  return voices.some((v) => v.lang.toLowerCase().startsWith(prefix))
}

export function selectPreferredVoice(language = 'en') {
  if (!isSpeechSynthesisSupported()) return null
  const voices = window.speechSynthesis.getVoices()
  if (!voices.length) return null

  const targetPrefix = language === 'te' ? 'te' : 'en-in'
  return (
    voices.find((v) => v.lang.toLowerCase().startsWith(targetPrefix)) ||
    voices.find((v) => v.lang.toLowerCase().startsWith(language === 'te' ? 'te' : 'en')) ||
    null
  )
}

/**
 * Backend text-to-speech fallback (POST /tts returning audio/mpeg).
 */
export async function synthesizeSpeech(text, language = 'en', signal) {
  return apiRequest('/tts', {
    method: 'POST',
    auth: true,
    responseType: 'blob',
    body: JSON.stringify({ text, language }),
    signal,
  })
}

/**
 * Fallback audio transcription using backend POST /transcribe (multipart/form-data).
 */
export async function transcribeAudio(audioBlob, language = 'en') {
  if (!audioBlob) {
    throw new Error('No audio recording provided.')
  }

  const formData = new FormData()
  const filename = audioBlob.name || 'recording.webm'
  formData.append('file', audioBlob, filename)
  formData.append('language', language)
  formData.append('language_hint', language)

  const data = await apiRequest('/transcribe', {
    method: 'POST',
    auth: true,
    body: formData,
  })

  return {
    transcript: data?.transcript || '',
    language: data?.language || language,
  }
}
