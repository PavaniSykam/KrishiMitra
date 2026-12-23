import { simulateDelay } from './api'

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
    nextSteps: [
      'Avoid excess nitrogen fertilizer for 10–14 days.',
      'Maintain proper drainage and monitor nearby tillers.',
      'Consult local agricultural officer for fungicide recommendation.',
    ],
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
    nextSteps: [
      'Install yellow and blue sticky traps (10–12 per acre).',
      'Remove severely stunted plants to limit spread.',
      'Seek advice from your nearest Krishi Vigyan Kendra (KVK).',
    ],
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
    nextSteps: [
      'Prune and dispose of severely affected lower leaves.',
      'Switch to base watering and avoid wetting foliage.',
      'Check with an agronomist on protective copper-based spray.',
    ],
  },
  {
    id: 'KM-2026-1015',
    cropName: 'Groundnut',
    date: '2026-12-02',
    issue: 'Tikka Leaf Spot',
    confidence: 84,
    severity: 'Moderate',
    summary:
      'Circular dark brown leaf spots with subtle yellow halos detected on mature foliage.',
    nextSteps: [
      'Avoid evening overhead sprinkler irrigation.',
      'Manage weeds in the lower canopy to reduce humidity.',
      'Re-inspect after 7 days for spreading spots.',
    ],
  },
  {
    id: 'KM-2026-1008',
    cropName: 'Cotton',
    date: '2026-11-26',
    issue: 'Angular Leaf Spot (Bacterial Blight)',
    confidence: 74,
    severity: 'Low–Moderate',
    summary:
      'Water-soaked angular spots bounded by leaf veins noted after recent rainfall.',
    nextSteps: [
      'Avoid field operations while leaves are wet.',
      'Ensure furrows drain excess water rapidly.',
      'Consult local cotton extension specialist before treatment.',
    ],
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
  await simulateDelay(350)
  return loadReports()
}

export function addReportFromDiagnosis(diagnosis) {
  const existing = loadReports()
  const newReport = {
    id: diagnosis.id,
    cropName: diagnosis.cropType,
    date: diagnosis.date,
    issue: diagnosis.condition,
    confidence: diagnosis.confidence,
    severity: diagnosis.severity,
    summary: diagnosis.summary,
    nextSteps: diagnosis.nextSteps || [],
  }
  const updated = [newReport, ...existing.filter((r) => r.id !== newReport.id)]
  saveReports(updated)
  return newReport
}

/**
 * Triggers a clean printable PDF report view (supports English and Telugu glyphs reliably)
 * and falls back to downloading a text summary if pop-ups are blocked.
 */
export function downloadReportPDF(report) {
  const stepsHtml = (report.nextSteps || [])
    .map((step) => `<li style="margin-bottom:6px;">${escapeHtml(step)}</li>`)
    .join('')

  const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>KrishiMitra Report - ${escapeHtml(report.id)}</title>
  <style>
    body { font-family: system-ui, 'Noto Sans Telugu', sans-serif; color: #111827; padding: 36px; max-width: 760px; margin: 0 auto; }
    .header { border-bottom: 2px solid #166534; padding-bottom: 14px; margin-bottom: 24px; display: flex; justify-content: space-between; align-items: baseline; }
    .brand { color: #166534; font-size: 24px; font-weight: 700; }
    .meta { color: #4b5563; font-size: 13px; }
    .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 20px; background: #f8faf7; padding: 16px; border: 1px solid #e5e7eb; border-radius: 8px; }
    .label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: #6b7280; }
    .value { font-size: 15px; font-weight: 600; margin-top: 2px; }
    .badge { display: inline-block; background: #fef3c7; color: #92400e; padding: 2px 10px; border-radius: 999px; font-size: 13px; font-weight: 600; }
    .section { margin-top: 20px; }
    .section h3 { font-size: 15px; color: #166534; margin-bottom: 8px; }
    .disclaimer { margin-top: 28px; padding: 12px 16px; background: #fffbeb; border: 1px solid #fcd34d; border-radius: 8px; font-size: 12px; color: #92400e; }
    @media print { .no-print { display: none; } }
  </style>
</head>
<body>
  <div class="header">
    <div class="brand">KrishiMitra</div>
    <div class="meta">Crop Health Report &bull; ${escapeHtml(report.id)}</div>
  </div>
  <div class="grid">
    <div><div class="label">Crop</div><div class="value">${escapeHtml(report.cropName || report.cropType || 'Crop')}</div></div>
    <div><div class="label">Date</div><div class="value">${escapeHtml(report.date || '')}</div></div>
    <div><div class="label">Likely Issue</div><div class="value">${escapeHtml(report.issue || report.condition || '')}</div></div>
    <div><div class="label">Confidence</div><div class="value"><span class="badge">${escapeHtml(String(report.confidence || 0))}%</span></div></div>
  </div>
  ${report.summary ? `<div class="section"><h3>Summary</h3><p>${escapeHtml(report.summary)}</p></div>` : ''}
  ${stepsHtml ? `<div class="section"><h3>Recommended Next Steps</h3><ol>${stepsHtml}</ol></div>` : ''}
  <div class="disclaimer">
    <strong>Advisory Disclaimer:</strong> AI-generated results are preliminary guidance only and are not guaranteed diagnoses. Always consult a qualified local agricultural officer before applying chemical treatments.
  </div>
  <script>window.onload = function() { window.print(); }</script>
</body>
</html>`

  const win = window.open('', '_blank', 'width=820,height=640')
  if (win) {
    win.document.open()
    win.document.write(html)
    win.document.close()
    return { mode: 'print' }
  }

  // Fallback direct text download if popup blocked
  const textContent = [
    `KrishiMitra Crop Health Report (${report.id})`,
    `Date: ${report.date}`,
    `Crop: ${report.cropName || report.cropType}`,
    `Likely Issue: ${report.issue || report.condition}`,
    `Confidence: ${report.confidence}%`,
    '',
    report.summary ? `Summary: ${report.summary}` : '',
    '',
    'Recommended Next Steps:',
    ...(report.nextSteps || []).map((s, i) => `${i + 1}. ${s}`),
    '',
    'Disclaimer: AI results are guidance only and not guaranteed diagnoses.',
  ].join('\n')

  const blob = new Blob([textContent], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${report.id}-crop-report.txt`
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
  return { mode: 'download' }
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;')
}
