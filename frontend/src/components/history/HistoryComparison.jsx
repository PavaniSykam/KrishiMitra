import { useNavigate } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowLeft,
  Camera,
  CheckCircle2,
  GitCompare,
  ImageOff,
  ListChecks,
  MessageSquareText,
} from 'lucide-react'
import { localizeCropName, localizeIssueText, useLanguage } from '../../contexts/LanguageContext'

function normalizeCrop(crop) {
  const c = String(crop || '').trim().toLowerCase()
  if (c === 'chilli') return 'chili'
  return c
}

function getPrimaryDisease(report) {
  if (Array.isArray(report?.possible_diseases) && report.possible_diseases[0]) {
    return report.possible_diseases[0]
  }
  return report?.issue || report?.condition || '—'
}

function getAlternatives(report) {
  if (Array.isArray(report?.possible_diseases) && report.possible_diseases.length > 1) {
    return report.possible_diseases.slice(1)
  }
  return []
}

function getQualityBadge(rawQuality, language) {
  const val = String(rawQuality || '').trim().toLowerCase()
  if (!val) {
    return {
      label: language === 'te' ? 'ఆమోదయోగ్యం' : 'Acceptable',
      cls: 'bg-[#ECFDF3] border-[#D1FADF] text-[#143A26]',
    }
  }
  if (val.includes('poor') || val.includes('blur') || val.includes('low')) {
    return {
      label: language === 'te' ? 'నాణ్యత తక్కువ' : 'Poor',
      cls: 'bg-[#FEF6E0] border-[#F3DFA6] text-[#B45309]',
    }
  }
  return {
    label: language === 'te' ? 'ఆమోదయోగ్యం' : 'Acceptable',
    cls: 'bg-[#ECFDF3] border-[#D1FADF] text-[#143A26]',
  }
}

function sortReportsChronologically(r1, r2) {
  const d1 = new Date(r1?.date || 0).getTime()
  const d2 = new Date(r2?.date || 0).getTime()
  if (!Number.isNaN(d1) && !Number.isNaN(d2) && d1 !== d2) {
    return d1 < d2 ? [r1, r2] : [r2, r1]
  }
  return String(r1?.id || '').localeCompare(String(r2?.id || '')) <= 0 ? [r1, r2] : [r2, r1]
}

function ScanCard({ report, heading, badgeClass, language }) {
  const primary = getPrimaryDisease(report)
  const alternatives = getAlternatives(report)
  const symptoms = Array.isArray(report?.visible_symptoms) ? report.visible_symptoms : []
  const quality = getQualityBadge(report?.imageQuality, language)

  return (
    <div className="rounded-2xl border border-[#E6E2D3] bg-[#FAFAF5] shadow-xs overflow-hidden flex flex-col">
      <div className="px-5 py-3.5 bg-white border-b border-[#E6E2D3] flex flex-wrap items-center justify-between gap-2">
        <span className={`inline-flex items-center rounded-full border px-3 py-0.5 text-xs font-semibold ${badgeClass}`}>
          {heading}
        </span>
        <span className="text-xs font-mono text-gray-500">
          {report.id} • {report.date}
        </span>
      </div>

      <div className="p-5 space-y-4 flex-1 bg-white">
        {/* Leaf Thumbnail */}
        <div className="rounded-xl border border-[#E6E2D3] bg-[#F8F6EE] h-40 flex items-center justify-center overflow-hidden">
          {report.thumbnail ? (
            <img
              src={report.thumbnail}
              alt={localizeCropName(report.cropName, language)}
              className="w-full h-full object-cover"
            />
          ) : (
            <div className="flex flex-col items-center gap-1.5 text-gray-400">
              <ImageOff className="h-7 w-7" />
              <span className="text-xs font-medium">
                {language === 'te' ? 'చిత్రం అందుబాటులో లేదు' : 'No image stored'}
              </span>
            </div>
          )}
        </div>

        {/* Crop & Image Quality */}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wide text-gray-500">
              {language === 'te' ? 'పంట' : 'Crop'}
            </p>
            <p className="text-sm font-bold text-[#143A26]">
              {localizeCropName(report.cropName, language)}
            </p>
          </div>
          <span
            className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${quality.cls}`}
          >
            <Camera className="h-3 w-3" />
            {quality.label}
          </span>
        </div>

        {/* Primary & Alternative Diseases */}
        <div className="rounded-xl border border-[#E6E2D3] bg-[#FAFAF5] p-3.5 space-y-2">
          <p className="text-[11px] font-semibold uppercase tracking-wide text-gray-500">
            {language === 'te' ? 'ప్రధాన వ్యాధి' : 'Primary Possible Disease'}
          </p>
          <p className="text-sm font-bold text-[#143A26]">{localizeIssueText(primary, language)}</p>

          {alternatives.length > 0 && (
            <div className="pt-2 border-t border-[#E6E2D3]">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-gray-500 mb-1">
                {language === 'te' ? 'ఇతర అవకాశాలు' : 'Alternative Diseases'}
              </p>
              <ul className="list-disc list-inside text-xs text-gray-700 space-y-0.5">
                {alternatives.map((alt, idx) => (
                  <li key={idx}>{localizeIssueText(alt, language)}</li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {/* Visible Symptoms */}
        <div>
          <p className="flex items-center gap-1.5 text-xs font-bold text-[#143A26] mb-2">
            <ListChecks className="h-3.5 w-3.5" />
            {language === 'te' ? 'కనిపించే లక్షణాలు' : 'Visible Symptoms'}
          </p>
          {symptoms.length === 0 ? (
            <p className="text-xs text-gray-500">
              {language === 'te' ? 'లక్షణాలు నమోదు చేయబడలేదు.' : 'No symptoms recorded.'}
            </p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {symptoms.map((symptom, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center rounded-full border border-[#E6E2D3] bg-[#F8F6EE] px-2.5 py-0.5 text-xs font-medium text-gray-800"
                >
                  {symptom}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default function HistoryComparison({ reports = [], onBack }) {
  const { language } = useLanguage()
  const navigate = useNavigate()

  if (reports.length < 2) return null

  const [previous, latest] = sortReportsChronologically(reports[0], reports[1])
  const sameCrop = normalizeCrop(previous.cropName) === normalizeCrop(latest.cropName)
  const prevPrimary = getPrimaryDisease(previous)
  const latestPrimary = getPrimaryDisease(latest)
  const sameDisease = sameCrop && prevPrimary.trim().toLowerCase() === latestPrimary.trim().toLowerCase()

  let banner = {
    cls: 'bg-[#EFF6FF] border-[#DBEAFE] border-l-[#2563EB] text-[#1E3A8A]',
    icon: GitCompare,
    text:
      language === 'te'
        ? 'వేర్వేరు పంటలు — సాధారణ పక్కపక్కన పోలిక చూపబడుతోంది.'
        : 'Different Crops — Showing general side-by-side comparison.',
  }

  if (sameCrop && sameDisease) {
    banner = {
      cls: 'bg-[#FEF6E0] border-[#F3DFA6] border-l-[#D97706] text-[#92400E]',
      icon: AlertTriangle,
      text:
        language === 'te'
          ? 'సమస్య కొనసాగుతోంది — తదుపరి నివారణ చర్యలను పరిశీలించండి.'
          : 'Condition Persisting — Consider follow-up preventive care.',
    }
  } else if (sameCrop && !sameDisease) {
    banner = {
      cls: 'bg-[#ECFDF3] border-[#D1FADF] border-l-[#1B4332] text-[#143A26]',
      icon: CheckCircle2,
      text:
        language === 'te'
          ? 'సమస్య మారింది — దిగువన లక్షణాల తేడాలను పరిశీలించండి.'
          : 'Condition Changed — Review symptom differences below.',
    }
  }

  const BannerIcon = banner.icon

  const handleAskChatbot = () => {
    const prevCropLabel = localizeCropName(previous.cropName, language)
    const latestCropLabel = localizeCropName(latest.cropName, language)
    const question =
      language === 'te'
        ? `నా రెండు పంట స్కాన్‌లను పోల్చి సలహా ఇవ్వండి: మునుపటి స్కాన్ (${previous.date}, ${prevCropLabel}) "${prevPrimary}" చూపింది మరియు తాజా స్కాన్ (${latest.date}, ${latestCropLabel}) "${latestPrimary}" చూపింది. నేను ఏమి చేయాలి?`
        : `Please compare my two crop scans and advise next steps: Previous scan (${previous.date}, ${prevCropLabel}) showed "${prevPrimary}" and Latest scan (${latest.date}, ${latestCropLabel}) showed "${latestPrimary}". What should I check or do next?`

    navigate('/chatbot', {
      state: {
        crop: latest.cropName,
        diseaseContext: latestPrimary,
        prefillQuestion: question,
      },
    })
  }

  return (
    <div className="space-y-5">
      {/* Status Change Summary Banner */}
      <div
        className={`flex items-start gap-3 rounded-2xl border border-l-4 px-5 py-4 shadow-xs ${banner.cls}`}
      >
        <BannerIcon className="h-5 w-5 shrink-0 mt-0.5" />
        <div>
          <p className="text-xs font-bold uppercase tracking-wide opacity-80">
            {language === 'te' ? 'స్థితి మార్పు సారాంశం' : 'Status Change'}
          </p>
          <p className="text-sm font-semibold mt-0.5">{banner.text}</p>
        </div>
      </div>

      {/* Side-by-Side Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <ScanCard
          report={previous}
          heading={language === 'te' ? 'మునుపటి స్కాన్ (రిపోర్ట్ A)' : 'Previous Scan (Report A)'}
          badgeClass="bg-[#F8F6EE] border-[#E6E2D3] text-gray-700"
          language={language}
        />
        <ScanCard
          report={latest}
          heading={language === 'te' ? 'తాజా స్కాన్ (రిపోర్ట్ B)' : 'Latest Scan (Report B)'}
          badgeClass="bg-[#E9F2EC] border-[#143A26]/15 text-[#143A26]"
          language={language}
        />
      </div>

      {/* Footer Actions */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
        <button
          type="button"
          onClick={onBack}
          className="inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-[#E6E2D3] bg-white px-5 text-sm font-semibold text-[#143A26] hover:bg-[#F8F6EE] transition-colors duration-150 cursor-pointer"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>{language === 'te' ? 'నివేదికలకు తిరిగి వెళ్ళండి' : 'Back to Reports'}</span>
        </button>

        <button
          type="button"
          onClick={handleAskChatbot}
          className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-5 text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150 cursor-pointer"
        >
          <MessageSquareText className="h-4 w-4" />
          <span>
            {language === 'te'
              ? 'ఈ మార్పు గురించి చాట్‌బాట్‌ను అడగండి'
              : 'Ask Chatbot About This Change'}
          </span>
        </button>
      </div>
    </div>
  )
}
