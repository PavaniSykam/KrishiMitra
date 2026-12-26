import { apiRequest } from './api'

/**
 * Calls POST /schemes/chat with { question, language }.
 * Cleanly distinguishes stub responses (status === "stub") from real answers.
 */
export async function askSchemesChat(question, language = 'en') {
  const trimmed = (question || '').trim()
  if (!trimmed) {
    const err = new Error(
      language === 'te'
        ? 'దయచేసి పథకం గురించి మీ ప్రశ్నను నమోదు చేయండి.'
        : 'Please enter a question about a government scheme.'
    )
    err.status = 422
    throw err
  }

  try {
    const data = await apiRequest('/schemes/chat', {
      method: 'POST',
      auth: true,
      body: JSON.stringify({
        question: trimmed,
        language: language === 'te' ? 'te' : 'en',
      }),
    })

    if (data?.status === 'stub') {
      return {
        isStub: true,
        status: 'stub',
        message:
          data?.message ||
          (language === 'te'
            ? 'పథకాల AI వివరాలు అనుసంధానం చేయబడుతున్నాయి — ప్రస్తుతానికి పైన ఉన్న ధృవీకరించిన పథకాలను చూడండి.'
            : 'Scheme AI details are being integrated — browse the verified scheme cards above in the meantime.'),
        sources: [],
      }
    }

    return {
      isStub: false,
      status: data?.status || 'ok',
      message: data?.answer || data?.message || '',
      sources: Array.isArray(data?.sources) ? data.sources : [],
    }
  } catch (err) {
    if (err?.status === 422) {
      throw new Error(
        language === 'te'
          ? 'దయచేసి చెల్లుబాటు అయ్యే ప్రశ్నను నమోదు చేయండి.'
          : err.message || 'Please enter a valid non-empty question.'
      )
    }
    throw err
  }
}
