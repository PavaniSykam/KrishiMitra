import { USER_STORAGE_KEY, apiRequest } from './api'

const INITIAL_REPORTS = []

function getActiveUserId() {
  try {
    const raw = localStorage.getItem(USER_STORAGE_KEY)
    if (!raw) return 'guest'
    const user = JSON.parse(raw)
    if (user?.isGuest || !user?.id) return 'guest'
    return String(user.id)
  } catch {
    return 'guest'
  }
}

function getReportsStorageKey(userId) {
  return `krishimitra_reports_${userId || getActiveUserId() || 'guest'}`
}

function loadReports(userId) {
  try {
    const raw = localStorage.getItem(getReportsStorageKey(userId))
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Array.isArray(parsed)) return parsed
    }
  } catch {
    // Fallback to empty list on invalid storage
  }
  return INITIAL_REPORTS
}

function saveReports(list, userId) {
  try {
    localStorage.setItem(getReportsStorageKey(userId), JSON.stringify(list))
  } catch {
    // Ignore storage errors
  }
}

/**
 * Backend-ready data fetcher for the active user's saved crop diagnosis reports.
 * Swap the body with `apiRequest('/reports', { method: 'GET', auth: true })` once the endpoint is live.
 */
export async function getUserReports(userId) {
  return loadReports(userId)
}

export async function fetchReports(userId) {
  return getUserReports(userId)
}

export function addReportFromDiagnosis(diagnosis, userId) {
  const existing = loadReports(userId)
  const cropName = diagnosis.crop || diagnosis.cropType || 'Crop'
  const newReport = {
    id: diagnosis.id,
    cropName,
    growthStage: diagnosis.growthStage || '',
    date: diagnosis.date,
    issue: diagnosis.condition,
    confidence: diagnosis.confidence,
    imageQuality: diagnosis.imageQuality || '',
    thumbnail: diagnosis.thumbnail || '',
    summary: diagnosis.advisorySummary || diagnosis.summary || '',
    visible_symptoms: diagnosis.visibleSymptoms || [],
    possible_diseases: diagnosis.possibleDiseases || [diagnosis.condition].filter(Boolean),
    preventive_advice: diagnosis.preventiveAdvice || diagnosis.advisorySummary || diagnosis.summary || '',
    sources: diagnosis.sources || [],
    language: diagnosis.language || 'en',
  }
  const updated = [newReport, ...existing.filter((r) => r.id !== newReport.id)]
  saveReports(updated, userId)
  return newReport
}

function normalizeStringArray(val) {
  if (Array.isArray(val)) return val.filter(Boolean).map(String)
  if (typeof val === 'string' && val.trim()) return [val.trim()]
  return []
}

/**
 * Requests a generated PDF from POST /report and triggers browser download as krishimitra_report.pdf.
 */
export async function downloadReportPDF(report, fallbackLanguage = 'en') {
  const payload = {
    crop: report.crop || report.cropName || report.cropType || 'Crop',
    growth_stage: report.growth_stage || report.growthStage || '',
    visible_symptoms: normalizeStringArray(report.visible_symptoms || report.visibleSymptoms),
    possible_diseases: normalizeStringArray(
      report.possible_diseases || report.possibleDiseases || report.issue || report.condition
    ),
    preventive_advice: normalizeStringArray(
      report.preventive_advice ||
        report.nextSteps ||
        report.advisorySummary ||
        report.summary
    ),
    sources: normalizeStringArray(report.sources),
    language: fallbackLanguage || report.language || 'en',
  }

  const blob = await apiRequest('/report', {
    method: 'POST',
    auth: true,
    responseType: 'blob',
    body: JSON.stringify(payload),
  })

  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'krishimitra_report.pdf'
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)

  return { mode: 'download', filename: 'krishimitra_report.pdf' }
}
