import { apiRequest } from './api'

const REPORTS_STORAGE_KEY = 'krishimitra_reports'

const INITIAL_REPORTS = [
  {
    id: 'KM-2026-1042',
    cropName: 'Rice',
    date: '2026-12-18',
    issue: 'Leaf Blast (Magnaporthe oryzae)',
    confidence: 86,
    severity: 'Moderate',
    summary:
      'Spindle-shaped lesions with grayish centers and dark brown borders detected on lower foliage.',
    visible_symptoms: ['Spindle-shaped lesions', 'Grayish leaf centers', 'Dark brown borders'],
    possible_diseases: ['Leaf Blast (Magnaporthe oryzae)'],
    preventive_advice:
      'Avoid excess nitrogen fertilizer for 10–14 days, maintain proper drainage, and consult your local agricultural officer.',
    sources: [],
  },
  {
    id: 'KM-2026-1038',
    cropName: 'Chili',
    date: '2026-12-14',
    issue: 'Chili Leaf Curl Virus (Suspected)',
    confidence: 78,
    severity: 'High',
    summary:
      'Upward curling and puckering of young leaves consistent with possible vector-borne viral stress.',
    visible_symptoms: ['Upward leaf curling', 'Leaf puckering'],
    possible_diseases: ['Chili Leaf Curl Virus (Suspected)'],
    preventive_advice:
      'Install yellow and blue sticky traps (10–12 per acre) and seek advice from your nearest KVK.',
    sources: [],
  },
  {
    id: 'KM-2026-1029',
    cropName: 'Tomato',
    date: '2026-12-09',
    issue: 'Early Blight (Alternaria solani)',
    confidence: 82,
    severity: 'Moderate',
    summary:
      'Concentric ring spots observed on older lower leaves with surrounding yellowing.',
    visible_symptoms: ['Concentric ring spots', 'Lower leaf yellowing'],
    possible_diseases: ['Early Blight (Alternaria solani)'],
    preventive_advice:
      'Prune severely affected lower leaves, water at the base, and check with an agronomist on protective sprays.',
    sources: [],
  },
]

function loadReports() {
  try {
    const raw = localStorage.getItem(REPORTS_STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Array.isArray(parsed) && parsed.length > 0) return parsed
    }
  } catch {
    // Fallback to initial data
  }
  return INITIAL_REPORTS
}

function saveReports(list) {
  try {
    localStorage.setItem(REPORTS_STORAGE_KEY, JSON.stringify(list))
  } catch {
    // Ignore storage errors
  }
}

export async function fetchReports() {
  return loadReports()
}

export function addReportFromDiagnosis(diagnosis) {
  const existing = loadReports()
  const cropName = diagnosis.crop || diagnosis.cropType || 'Crop'
  const newReport = {
    id: diagnosis.id,
    cropName,
    growthStage: diagnosis.growthStage || '',
    date: diagnosis.date,
    issue: diagnosis.condition,
    confidence: diagnosis.confidence,
    summary: diagnosis.advisorySummary || diagnosis.summary || '',
    visible_symptoms: diagnosis.visibleSymptoms || [],
    possible_diseases: diagnosis.possibleDiseases || [diagnosis.condition].filter(Boolean),
    preventive_advice: diagnosis.advisorySummary || diagnosis.summary || '',
    sources: diagnosis.sources || [],
    language: diagnosis.language || 'en',
  }
  const updated = [newReport, ...existing.filter((r) => r.id !== newReport.id)]
  saveReports(updated)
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
    language: report.language || fallbackLanguage,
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
