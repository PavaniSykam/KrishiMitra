import { useLanguage } from '../../contexts/LanguageContext'

export default function ConfidenceIndicator({ value = 0, showBar = true, compact = false }) {
  const { language, t } = useLanguage()
  const clamped = Math.max(0, Math.min(100, Number(value) || 0))

  let badgeClass = 'bg-[#FEF3C7] text-[#92400e] border-[#D97706]/30'
  let barClass = 'bg-[#D97706]'
  let label = language === 'te' ? 'మధ్యస్థం' : 'Moderate'

  if (clamped >= 80) {
    badgeClass = 'bg-[#DCFCE7] text-[#166534] border-[#166534]/25'
    barClass = 'bg-[#166534]'
    label = language === 'te' ? 'అధికం' : 'High'
  } else if (clamped < 60) {
    badgeClass = 'bg-red-50 text-red-800 border-red-200'
    barClass = 'bg-red-600'
    label = language === 'te' ? 'తక్కువ' : 'Low'
  }

  if (compact) {
    return (
      <span
        className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${badgeClass}`}
      >
        {clamped}%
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
          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${badgeClass}`}
        >
          {clamped}% • {label}
        </span>
      </div>
      {showBar && (
        <div className="h-2.5 w-full rounded-full bg-[#E5E7EB] overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-500 ${barClass}`}
            style={{ width: `${clamped}%` }}
            role="progressbar"
            aria-valuenow={clamped}
            aria-valuemin={0}
            aria-valuemax={100}
          />
        </div>
      )}
    </div>
  )
}
