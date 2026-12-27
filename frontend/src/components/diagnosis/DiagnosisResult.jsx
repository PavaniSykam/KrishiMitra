
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  ListChecks,
  Save,
  Loader2,
  Check
} from 'lucide-react'

import { useLanguage } from '../../contexts/languageUtils'
import ConfidenceIndicator from './ConfidenceIndicator'
import ReportDownload from '../reports/ReportDownload'

export default function DiagnosisResult({
  result,
  onSaveCheckup,
  isSaving = false,
  isSaved = false
}) {
  const { t, language } = useLanguage()

  if (!result) return null

  const cropLabel = result.crop || result.cropType || 'Crop'
  const possibleDiseases = result.possibleDiseases || []
  const visibleSymptoms = result.visibleSymptoms || []
  const advisorySummary = result.advisorySummary || result.summary || ''

  return (
    <div className="rounded-2xl border border-[#E6E2D3] bg-white shadow-xs p-5 sm:p-6 space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#E6E2D3] pb-4">
        <div>
          <span className="inline-block text-xs font-semibold uppercase tracking-wide text-[#2D6A4F] mb-1">
            {t.diagnosis.likelyCondition} • {result.id}
          </span>

          <h2 className="text-xl font-bold text-gray-900">
            {result.condition}
          </h2>

          <p className="mt-1 text-sm text-gray-600 flex flex-wrap items-center gap-x-2 gap-y-1">
            <span>{cropLabel}</span>
            <span>•</span>
            <span>{result.date}</span>

            {result.imageQuality && (
              <>
                <span>•</span>
                <span className="inline-flex items-center gap-1 text-xs font-medium text-gray-700 bg-[#F8FAF7] border border-[#E5E7EB] rounded-full px-2 py-0.5">
                  <Camera className="h-3 w-3 text-[#166534]" />
                  {result.imageQuality}
                </span>
              </>
            )}
          </p>
        </div>

        <ReportDownload
          report={{
            ...result,
            crop: cropLabel,
            cropName: cropLabel,
            issue: result.condition,
            visible_symptoms: visibleSymptoms,
            possible_diseases: possibleDiseases,
            preventive_advice: advisorySummary,
            sources: result.sources || [],
            language: result.language || language,
          }}
          label={t.diagnosis.downloadPdf}
          variant="primary"
        />
      </div>

      <ConfidenceIndicator value={result.confidence} />

      {advisorySummary && (
        <p className="text-sm leading-relaxed whitespace-pre-line text-gray-700 bg-[#F8F6EE] rounded-xl border border-[#E6E2D3] p-4">
          {advisorySummary}
        </p>
      )}

      {visibleSymptoms.length > 0 && (
        <div>
          <h3 className="flex items-center gap-2 text-sm font-bold text-gray-900 mb-2">
            <ListChecks className="h-4 w-4 text-[#166534]" />
            {language === 'te' ? 'కనిపించే లక్షణాలు' : 'Visible Symptoms'}
          </h3>

          <div className="flex flex-wrap gap-2">
            {visibleSymptoms.map((symptom, index) => (
              <span
                key={index}
                className="inline-flex items-center rounded-full border border-[#E5E7EB] bg-[#F8FAF7] px-3 py-1 text-xs font-medium text-gray-800"
              >
                {symptom}
              </span>
            ))}
          </div>
        </div>
      )}

      {possibleDiseases.length > 0 && (
        <div>
          <h3 className="flex items-center gap-2 text-sm font-bold text-gray-900 mb-2.5">
            <CheckCircle2 className="h-4 w-4 text-[#166534]" />
            {language === 'te' ? 'అనుమానిత వ్యాధులు' : 'Possible Diseases'}
          </h3>

          <ul className="space-y-2">
            {possibleDiseases.map((disease, index) => (
              <li
                key={index}
                className="flex items-start gap-2.5 text-sm text-gray-700 leading-relaxed"
              >
                <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#DCFCE7] text-[#166534] text-xs font-bold mt-0.5">
                  {index + 1}
                </span>
                <span>{disease}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="flex items-start gap-2.5 rounded-xl border border-[#F3DFA6] border-l-4 border-l-[#D97706] bg-[#FEF6E0] px-4 py-3 text-xs leading-relaxed text-[#92400E]">
        <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-[#D97706]" />
        <p>{result.disclaimer}</p>
      </div>

      {/* Save Checkup Button */}
      <button
        type="button"
        onClick={onSaveCheckup}
        disabled={isSaving || isSaved}
        className="w-full h-12 inline-flex items-center justify-center gap-2 rounded-xl bg-[#1B4332] text-sm font-semibold text-white hover:bg-[#143326] transition-colors cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed"
      >
        {isSaving ? (
          <>
            <Loader2 className="h-5 w-5 animate-spin" />
            {language === 'te' ? 'సేవ్ అవుతోంది...' : 'Saving Checkup...'}
          </>
        ) : isSaved ? (
          <>
            <Check className="h-5 w-5" />
            {language === 'te' ? 'సేవ్ అయింది' : 'Checkup Saved'}
          </>
        ) : (
          <>
            <Save className="h-5 w-5" />
            {language === 'te' ? 'చెకప్ సేవ్ చేయండి' : 'Save Checkup'}
          </>
        )}
      </button>
    </div>
  )
}
