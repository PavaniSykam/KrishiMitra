import { apiRequest } from './api'

/**
 * Fetches live weather & advisories from the FastAPI backend:
 * GET /weather?location=<name>&language=<en|te>
 */
export async function fetchBackendWeather(locationName = 'Vijayawada', language = 'en') {
  const params = new URLSearchParams({
    location: locationName,
    language: language === 'te' ? 'te' : 'en',
  })

  try {
    const data = await apiRequest(`/weather?${params.toString()}`, {
      method: 'GET',
      auth: true,
    })

    const current = data?.current || {}
    const rainChance = data?.forecast?.[0]?.precipitation_probability_max ?? 0

    return {
      locationName: data?.location?.name || locationName,
      temperature: Math.round(Number(current.temperature_2m ?? 0)),
      humidity: Math.round(Number(current.relative_humidity_2m ?? 0)),
      windSpeed: Math.round(Number(current.wind_speed_10m ?? 0)),
      rainChance: Math.round(Number(rainChance) || 0),
      advisoryNotes: Array.isArray(data?.advisory_notes)
        ? data.advisory_notes.filter(Boolean).map(String)
        : [],
      fetchedAt: new Date().toLocaleTimeString(language === 'te' ? 'te-IN' : 'en-IN', {
        hour: '2-digit',
        minute: '2-digit',
      }),
    }
  } catch (err) {
    const status = err?.status
    if (status === 400 || status === 404) {
      throw new Error(
        language === 'te'
          ? 'ఎంచుకున్న ప్రాంతం వివరాలు లభించలేదు. దయచేసి వేరే ప్రాంతాన్ని ఎంచుకోండి.'
          : err.message || 'Location not found. Please select another location.'
      )
    }
    if (status === 502 || status === 504) {
      throw new Error(
        language === 'te'
          ? 'వాతావరణ సేవ తాత్కాలికంగా అందుబాటులో లేదు. దయచేసి మళ్లీ ప్రయత్నించండి.'
          : 'Weather service is temporarily unavailable. Please retry.'
      )
    }
    throw err
  }
}
