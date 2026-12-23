import { useLanguage } from '../../contexts/LanguageContext'

function parseConfidence(value) {
  if (typeof value === 'number' && !Number.isNaN(value)) {
    const pct = value <= 1 ? Math.round(value * 100) : Math.round(value)
    return { pct: Math.max(0, Math.min(100, pct)), customLabel: '' }
  }
  if (typeof value === 'string') {
    const lower = value.trim().toLowerCase()
    const numeric = Number(lower.replace('%', ''))
    if (!Number.isNaN(numeric) && lower !== '') {
      const pct = numeric <= 1 ? Math.round(numeric * 100) : Math.round(numeric)
      return { pct: Math.max(0, Math.min(100, pct)), customLabel: '' }
    }
    if (lower.includes('high')) return { pct: 85, customLabel: value.trim() }
    if (lower.includes('medium') || lower.includes('moderate')) {
      return { pct: 60, customLabel: value.trim() }
    }
    if (lower.includes('low')) return { pct: 35, customLabel: value.trim() }
    return { pct: 50, customLabel: value.trim() }
  }
  return { pct: 0, customLabel: '' }
}

export default function ConfidenceIndicator({ value = 0, showBar = true, compact = false }) {
  const { language, t } = useLanguage()
  const { pct, customLabel } = parseConfidence(value)

  let badgeClass = 'bg-[#FEF3C7] text-[#92400e] border-[#D97706]/30'
  let barClass = 'bg-[#D97706]'
  let label = customLabel || (language === 'te' ? 'మధ్యస్థం' : 'Moderate')

  if (pct >= 80) {
    badgeClass = 'bg-[#DCFCE7] text-[#166534] border-[#166534]/25'
    barClass = 'bg-[#166534]'
    label = customLabel || (language === 'te' ? 'అధికం' : 'High')
  } else if (pct < 60) {
    badgeClass = 'bg-red-50 text-red-800 border-red-200'
    barClass = 'bg-red-600'
    label = customLabel || (language === 'te' ? 'తక్కువ' : 'Low')
  }

  const displayText = customLabel ? label : `${pct}%`

  if (compact) {
    return (
      <span
        className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize ${badgeClass}`}
      >
        {displayText}
      </span>
    )
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-wide text-gray-500">
          {t.diagnosis.confidence}
        </span>
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize ${badgeClass}`}
        >
          {customLabel ? label : `${pct}% • ${label}`}
        </span>
      </div>
      {showBar && (
        <div className="h-2.5 w-full rounded-full bg-[#E5E7EB] overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-500 ${barClass}`}
            style={{ width: `${pct}%` }}
            role="progressbar"
            aria-valuenow={pct}
            aria-valuemin={0}
            aria-valuemax={100}
          />
        </div>
      )}
    </div>
  )
}
