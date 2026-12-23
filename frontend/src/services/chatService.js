import { apiRequest } from './api'

export const STARTER_QUESTIONS = {
  en: [
    'Why are my rice leaves turning yellow?',
    'How can I control whiteflies in chili naturally?',
    'What is the best watering schedule for tomato?',
    'How to improve soil health after cotton harvest?',
  ],
  te: [
    'నా వరి ఆకులు పసుపు రంగులోకి ఎందుకు మారుతున్నాయి?',
    'మిర్చిలో తెల్లదోమను సహజంగా ఎలా నియంత్రించాలి?',
    'టమాటాకు నీరు పోయడానికి ఉత్తమ సమయం ఏది?',
    'పత్తి కోత తర్వాత భూసారాన్ని ఎలా పెంచాలి?',
  ],
}

/**
 * Sends a farming question to POST /chat and returns the assistant message with optional sources.
 */
export async function sendChatMessage({
  message,
  question,
  language = 'en',
  crop = '',
  diseaseContext = '',
}) {
  const prompt = (question || message || '').trim()
  if (!prompt) {
    throw new Error('Please enter a question.')
  }

  const data = await apiRequest('/chat', {
    method: 'POST',
    auth: true,
    body: JSON.stringify({
      question: prompt,
      language,
      crop: crop || undefined,
      disease_context: diseaseContext || undefined,
    }),
  })

  const sources = Array.isArray(data?.sources)
    ? data.sources
        .map((src) => (typeof src === 'string' ? src : src?.title || src?.name || src?.source || ''))
        .filter(Boolean)
    : []

  return {
    id: `msg-${Date.now()}`,
    role: 'assistant',
    text: data?.answer || data?.response || '',
    sources,
    language: data?.language || language,
    timestamp: new Date().toISOString(),
  }
}
