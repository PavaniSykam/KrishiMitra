/**
 * Browser Web Speech API helpers for voice input and text-to-speech output.
 * Cleanly separated so backend Whisper/TTS endpoints can be plugged in later.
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

export function selectPreferredVoice(language = 'en') {
  if (!isSpeechSynthesisSupported()) return null
  const voices = window.speechSynthesis.getVoices()
  if (!voices.length) return null

  const targetPrefix = language === 'te' ? 'te' : 'en-in'
  return (
    voices.find((v) => v.lang.toLowerCase().startsWith(targetPrefix)) ||
    voices.find((v) => v.lang.toLowerCase().startsWith(language === 'te' ? 'te' : 'en')) ||
    voices[0]
  )
}
