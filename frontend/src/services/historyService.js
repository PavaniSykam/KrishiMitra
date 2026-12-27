
import { apiRequest } from './api'

// Convert confidence into backend format (0 to 1)
function normalizeConfidence(value) {
  if (value === null || value === undefined || value === '') {
    return null
  }

  const number = Number(value)

  if (!Number.isFinite(number)) {
    return null
  }

  return number > 1 ? number / 100 : number
}

// Fetch crop diagnosis history
export async function fetchDiagnosisHistory({ crop } = {}) {
  const query = crop
    ? `?crop=${encodeURIComponent(crop)}`
    : ''

  return apiRequest(`/history/diagnoses${query}`, {
    method: 'GET',
    auth: true,
  })
}

// Save a manual checkup record from Health Monitor
export async function saveDiagnosisRecord(record) {
  const payload = {
    crop: record.crop || 'Crop',
    growth_stage: record.growthStage || 'Unknown',
    visible_symptoms: record.visibleSymptoms || [],
    possible_diseases: record.possibleDiseases || [],
    confidence: normalizeConfidence(record.confidence),
    image_quality: record.imageQuality || 'Acceptable',

    // Limit advisory summary to 2000 characters
    advisory_summary: (record.advisorySummary || '').slice(0, 2000),

    language: record.language || 'en',
    created_at: new Date().toISOString(),
  }

  return apiRequest('/history/diagnoses', {
    method: 'POST',
    auth: true,
    body: JSON.stringify(payload),
  })
}

// Save AI/RAG diagnosis from Diagnosis page
export async function saveDiagnosisHistory(result) {
  return saveDiagnosisRecord({
    crop: result.crop || result.cropType || 'Crop',
    growthStage: result.growthStage || 'Unknown',
    visibleSymptoms: result.visibleSymptoms || [],
    possibleDiseases: result.possibleDiseases || [],
    confidence: result.rawConfidence ?? result.confidence,
    imageQuality: result.imageQuality || 'Acceptable',
    advisorySummary: result.advisorySummary || result.summary || '',
    language: result.language || 'en',
  })
}

// Analyze crop health trend
export async function analyzeCropHealthTrend({
  crop,
  preferredLanguage = 'en',
} = {}) {
  return apiRequest('/history/analyze', {
    method: 'POST',
    auth: true,
    body: JSON.stringify({
      crop: crop || 'Tomato',
      preferred_language: preferredLanguage,
      limit: 10,
    }),
  })
}
