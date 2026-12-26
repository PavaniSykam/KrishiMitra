import { USER_STORAGE_KEY, apiRequest, getAuthToken } from './api'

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

function formatDate(isoOrDate) {
  if (!isoOrDate) return new Date().toISOString().split('T')[0]
  const raw = String(isoOrDate)
  if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) return raw
  const d = new Date(raw)
  if (Number.isNaN(d.getTime())) return raw
  return d.toISOString().split('T')[0]
}

function mapHistoryItemToReport(item) {
  const diseases = Array.isArray(item?.possible_diseases)
    ? item.possible_diseases.filter(Boolean).map(String)
    : []
  const symptoms = Array.isArray(item?.visible_symptoms)
    ? item.visible_symptoms.filter(Boolean).map(String)
    : []
  const primaryDisease = diseases[0] || item?.issue || item?.condition || '—'
  const advisory = item?.advisory_summary || item?.summary || ''

  return {
    id: item?.record_id || item?.id || `KM-${Date.now()}`,
    record_id: item?.record_id || item?.id || '',
    cropName: item?.crop_name || item?.cropName || item?.crop || 'Crop',
    growthStage: item?.growth_stage || item?.growthStage || '',
    date: formatDate(item?.created_at || item?.date),
    issue: primaryDisease,
    confidence: typeof item?.confidence === 'number' ? item.confidence : 0,
    imageQuality: item?.image_quality || item?.image_metadata?.quality || '',
    imageMetadata: item?.image_metadata || null,
    thumbnail: item?.thumbnail || '', // Raw image bytes are not stored in MongoDB
    summary: advisory,
    visible_symptoms: symptoms,
    possible_diseases: diseases.length > 0 ? diseases : [primaryDisease].filter(Boolean),
    preventive_advice: advisory,
    sources: Array.isArray(item?.sources) ? item.sources : [],
    language: item?.language || 'en',
  }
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
 * Fetches a single history record by ID: GET /history/{record_id} (authenticated).
 */
export async function getHistoryRecordById(recordId) {
  const data = await apiRequest(`/history/${encodeURIComponent(recordId)}`, {
    method: 'GET',
    auth: true,
  })
  return mapHistoryItemToReport(data)
}

/**
 * Authenticated fetcher for GET /history?limit=20&skip=0.
 * Falls back to user-scoped localStorage for guests or when offline.
 */
export async function getUserReports(userId, { limit = 20, skip = 0 } = {}) {
  const token = getAuthToken()
  if (!token) {
    return loadReports(userId)
  }

  try {
    const params = new URLSearchParams({
      limit: String(limit),
      skip: String(skip),
    })
    const data = await apiRequest(`/history?${params.toString()}`, {
      method: 'GET',
      auth: true,
    })
    const items = Array.isArray(data?.items) ? data.items : Array.isArray(data) ? data : []
    const mapped = items.map(mapHistoryItemToReport)
    saveReports(mapped, userId)
    return mapped
  } catch (err) {
    if (err?.status === 401) {
      const authErr = new Error('Please sign in again to view your saved history.')
      authErr.status = 401
      throw authErr
    }
    if (err?.status === 503) {
      const dbErr = new Error('History database is temporarily unavailable. Showing cached reports.')
      dbErr.status = 503
      dbErr.fallbackItems = loadReports(userId)
      throw dbErr
    }
    // Graceful fallback to local cached reports on unexpected network error
    return loadReports(userId)
  }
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
    preventive_advice:
      diagnosis.preventiveAdvice || diagnosis.advisorySummary || diagnosis.summary || '',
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
