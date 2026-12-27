import { apiRequest } from './api'

/**
 * Request Open-Meteo + RAG + Groq weather-based crop advisory from POST /weather/advise.
 * Always sends `auth: true` so the backend JWT Bearer token is included.
 */
export async function fetchWeatherAdvisory({
  location = '',
  latitude = '',
  longitude = '',
  crop = '',
  growthStage = 'Unknown',
  preferredLanguage = 'en',
}) {
  const cleanCrop = String(crop || '').trim()
  if (!cleanCrop) {
    throw new Error('Crop name is required.')
  }

  const cleanLocation = String(location || '').trim()
  const hasLat = latitude !== '' && latitude !== null && latitude !== undefined
  const hasLon = longitude !== '' && longitude !== null && longitude !== undefined

  if (hasLat !== hasLon) {
    throw new Error('Please provide both latitude and longitude, or leave both blank.')
  }

  let latNum = null
  let lonNum = null
  if (hasLat && hasLon) {
    latNum = Number(latitude)
    lonNum = Number(longitude)
    if (Number.isNaN(latNum) || latNum < -90 || latNum > 90) {
      throw new Error('Latitude must be between -90 and 90.')
    }
    if (Number.isNaN(lonNum) || lonNum < -180 || lonNum > 180) {
      throw new Error('Longitude must be between -180 and 180.')
    }
  }

  if (!cleanLocation && latNum === null) {
    throw new Error('Please enter a location name or valid coordinates.')
  }

  return apiRequest('/weather/advise', {
    method: 'POST',
    auth: true,
    body: JSON.stringify({
      location: cleanLocation || null,
      latitude: latNum,
      longitude: lonNum,
      crop: cleanCrop,
      growth_stage: String(growthStage || 'Unknown').trim() || 'Unknown',
      preferred_language: preferredLanguage === 'te' ? 'te' : 'en',
    }),
  })
}
