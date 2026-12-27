import { AUTH_TOKEN_KEY, apiRequest } from './api'

export const CROP_OPTIONS = [
  { value: 'Rice', label: { en: 'Rice (Paddy)', te: 'వరి' } },
  { value: 'Tomato', label: { en: 'Tomato', te: 'టమాటా' } },
  { value: 'Chili', label: { en: 'Chili', te: 'మిర్చి' } },
  { value: 'Cotton', label: { en: 'Cotton', te: 'పత్తి' } },
  { value: 'Maize', label: { en: 'Maize (Corn)', te: 'మొక్కజొన్న' } },
  { value: 'Groundnut', label: { en: 'Groundnut', te: 'వేరుశనగ' } },
  { value: 'Other', label: { en: 'Other Crop', te: 'ఇతర పంట' } },
]

function normalizeList(value) {
  if (Array.isArray(value)) return value.filter(Boolean).map(String)
  if (typeof value === 'string' && value.trim()) return [value.trim()]
  return []
}

function normalizeConfidence(value) {
  if (typeof value === 'number' && !Number.isNaN(value)) {
    return value <= 1 ? Math.round(value * 100) : Math.round(value)
  }
  if (typeof value === 'string') {
    const trimmed = value.trim().toLowerCase()
    const num = Number(trimmed.replace('%', ''))
    if (!Number.isNaN(num) && trimmed !== '') {
      return num <= 1 ? Math.round(num * 100) : Math.round(num)
    }
    return value
  }
  return 0
}

/**
 * Sends crop photo and optional metadata to POST /upload (multipart/form-data).
 */
export async function analyzeCrop({
  imageFile,
  cropType = 'Rice',
  growthStage = '',
  symptoms = '',
  language = 'en',
}) {
  if (!imageFile) {
    throw new Error(
      language === 'te'
        ? 'దయచేసి విశ్లేషణ కోసం పంట ఫోటోను అప్‌లోడ్ చేయండి.'
        : 'Please upload a crop image before analyzing.'
    )
  }

  const formData = new FormData()
  formData.append('file', imageFile)
  formData.append('crop_type', cropType)
  formData.append('language', language)
  if (growthStage?.trim()) formData.append('growth_stage', growthStage.trim())
  if (symptoms?.trim()) formData.append('symptoms', symptoms.trim())

  const token = localStorage.getItem(AUTH_TOKEN_KEY)
  const headers = token ? { Authorization: `Bearer ${token}` } : {}

  const data = await apiRequest('/upload', {
    method: 'POST',
    auth: true,
    headers,
    body: formData,
  })

  const visibleSymptoms = normalizeList(data?.visible_symptoms)
  const possibleDiseases = normalizeList(data?.possible_diseases)
  const primaryDisease =
    data?.condition_name ||
    possibleDiseases[0] ||
    (language === 'te' ? 'నిర్ధారణ అవసరం' : 'Further inspection needed')
  const reportId = `KM-${new Date().getFullYear()}-${String(Math.floor(1000 + Math.random() * 9000))}`

  const whatWeSee = normalizeList(data?.what_we_see)
  const immediateActions = normalizeList(data?.immediate_actions)
  const preventionSteps = normalizeList(data?.prevention_steps)
  const treatmentSchedule =
    data?.treatment_schedule && typeof data.treatment_schedule === 'object'
      ? {
          spray_note: data.treatment_schedule.spray_note || '',
          options: Array.isArray(data.treatment_schedule.options)
            ? data.treatment_schedule.options
            : [],
        }
      : null
  const technicalDetails =
    data?.technical_details && typeof data.technical_details === 'object'
      ? {
          growth_stage_note: data.technical_details.growth_stage_note || '',
          alternative_causes: normalizeList(data.technical_details.alternative_causes),
          disclaimer: data.technical_details.disclaimer || '',
        }
      : null

  return {
    id: data?.id || reportId,
    crop: data?.crop || cropType,
    cropType: data?.crop || cropType,
    growthStage: growthStage?.trim() || '',
    date: new Date().toISOString().split('T')[0],
    imageName: imageFile.name,
    condition: primaryDisease,
    condition_name: data?.condition_name || primaryDisease,
    severity: data?.severity || '',
    one_line_summary: data?.one_line_summary || '',
    what_we_see: whatWeSee.length > 0 ? whatWeSee : visibleSymptoms,
    immediate_actions: immediateActions,
    treatment_schedule: treatmentSchedule,
    prevention_steps: preventionSteps,
    technical_details: technicalDetails,
    possibleDiseases,
    visibleSymptoms,
    confidence: normalizeConfidence(data?.confidence),
    rawConfidence: data?.confidence ?? null,
    imageQuality: data?.image_quality || '',
    summary: data?.advisory_summary || '',
    advisorySummary: data?.advisory_summary || '',
    disclaimer:
      technicalDetails?.disclaimer ||
      data?.disclaimer ||
      (language === 'te'
        ? 'ఈ AI ఫలితం ప్రాథమిక మార్గదర్శకత్వం మాత్రమే. ఇది ఖచ్చితమైన నిర్ధారణ కాదు. మందుల పిచికారీ ముందు స్థానిక వ్యవసాయ అధికారిని సంప్రదించండి.'
        : 'AI-generated results are for preliminary guidance only and are not guaranteed diagnoses. Always verify with a qualified agricultural officer before applying treatments.'),
    sources: normalizeList(data?.sources),
    language,
  }
}
