import { AlertTriangle, CheckCircle2, ShieldCheck } from 'lucide-react'
import { useLanguage } from '../../contexts/LanguageContext'
import ConfidenceIndicator from './ConfidenceIndicator'
import ReportDownload from '../reports/ReportDownload'

export default function DiagnosisResult({ result }) {
  const { t } = useLanguage()

  if (!result) return null

  return (
    <div className="rounded-2xl border border-[#E5E7EB] bg-white p-5 sm:p-6 space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#E5E7EB] pb-4">
        <div>
          <span className="inline-block text-xs font-semibold uppercase tracking-wide text-[#166534] mb-1">
            {t.diagnosis.likelyCondition} • {result.id}
          </span>
          <h2 className="text-xl font-bold text-gray-900">{result.condition}</h2>
          <p className="mt-1 text-sm text-gray-600">
            {result.cropType} • {result.date} • {t.diagnosis.severity}:{' '}
            <span className="font-semibold text-[#92400e]">{result.severity}</span>
          </p>
        </div>
        <ReportDownload
          report={{
            ...result,
            cropName: result.cropType,
            issue: result.condition,
          }}
          label={t.diagnosis.downloadPdf}
          variant="primary"
        />
      </div>

      <ConfidenceIndicator value={result.confidence} />

      <p className="text-sm leading-relaxed text-gray-700 bg-[#F8FAF7] rounded-xl border border-[#E5E7EB] p-4">
        {result.summary}
      </p>

      <div>
        <h3 className="flex items-center gap-2 text-sm font-bold text-gray-900 mb-2.5">
          <CheckCircle2 className="h-4 w-4 text-[#166534]" />
          {t.diagnosis.nextSteps}
        </h3>
        <ul className="space-y-2">
          {(result.nextSteps || []).map((step, index) => (
            <li key={index} className="flex items-start gap-2.5 text-sm text-gray-700 leading-relaxed">
              <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#DCFCE7] text-[#166534] text-xs font-bold mt-0.5">
                {index + 1}
              </span>
              <span>{step}</span>
            </li>
          ))}
        </ul>
      </div>

      {result.preventiveTips?.length > 0 && (
        <div>
          <h3 className="flex items-center gap-2 text-sm font-bold text-gray-900 mb-2">
            <ShieldCheck className="h-4 w-4 text-[#166534]" />
            {t.diagnosis.preventiveTips}
          </h3>
          <ul className="list-disc list-inside space-y-1 text-sm text-gray-600">
            {result.preventiveTips.map((tip, index) => (
              <li key={index}>{tip}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="flex items-start gap-2.5 rounded-xl border border-[#D97706]/35 bg-[#FFFBEB] px-4 py-3 text-xs leading-relaxed text-[#92400e]">
        <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-[#D97706]" />
        <p>{result.disclaimer}</p>
      </div>
    </div>
  )
}
