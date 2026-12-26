import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Camera,
  CheckCircle2,
  Leaf,
  ListChecks,
  Loader2,
  MessageSquareText,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react'
import { localizeCropName, useLanguage } from '../../contexts/LanguageContext'
import { sendChatMessage } from '../../services/chatService'
import ReportDownload from '../reports/ReportDownload'

function getImageQualityMeta(rawQuality, language) {
  const val = String(rawQuality || '').trim().toLowerCase()
  if (val === 'acceptable' || val === 'good') {
    return {
      text:
        language === 'te'
          ? 'చిత్ర నాణ్యత: ఆమోదయోగ్యం'
          : 'Image Quality: Acceptable',
      cls: 'bg-[#ECFDF3] border-[#D1FADF] text-[#143A26]',
    }
  }
  if (val === 'poor' || val === 'blurry') {
    return {
      text:
        language === 'te'
          ? 'చిత్ర నాణ్యత: తక్కువ — స్పష్టమైన వెలుతురులో మళ్లీ ఫోటో తీయండి'
          : 'Image Quality: Poor — Consider retaking in clear daylight',
      cls: 'bg-[#FEF6E0] border-[#F3DFA6] text-[#B45309]',
    }
  }
  const readable = val ? val.replaceAll('_', ' ') : language === 'te' ? 'సమీక్షలో ఉంది' : 'Reviewed'
  return {
    text:
      language === 'te' ? `చిత్ర నాణ్యత: ${readable}` : `Image Quality: ${readable}`,
    cls: 'bg-[#F8F6EE] border-[#E6E2D3] text-gray-700',
  }
}

function parseBulletLines(text) {
  if (!text) return []
  return text
    .split(/\r?\n+/)
    .map((line) => line.replace(/^[-*•\d.)]+\s*/, '').trim())
    .filter(Boolean)
}

export default function DiagnosisResult({ result, previewUrl }) {
  const { t, language } = useLanguage()
  const navigate = useNavigate()

  const [preventiveAdvice, setPreventiveAdvice] = useState('')
  const [preventiveSources, setPreventiveSources] = useState([])
  const [loadingPreventive, setLoadingPreventive] = useState(false)
  const [preventiveError, setPreventiveError] = useState('')
  const lastFetchedKeyRef = useRef('')

  const cropLabel = result?.crop || result?.cropType || 'Crop'
  const localizedCrop = localizeCropName(cropLabel, language)
  const possibleDiseases = result?.possibleDiseases || []
  const primaryDisease = possibleDiseases[0] || result?.condition || ''
  const visibleSymptoms = result?.visibleSymptoms || []
  const advisorySummary = result?.advisorySummary || result?.summary || ''

  const fetchKey = primaryDisease ? `${result?.id || ''}|${cropLabel}|${primaryDisease}|${language}` : ''

  const fetchPreventiveMethods = useCallback(
    async (force = false) => {
      if (!cropLabel || !primaryDisease) return
      if (!force && lastFetchedKeyRef.current === fetchKey) return

      lastFetchedKeyRef.current = fetchKey
      setLoadingPreventive(true)
      setPreventiveError('')

      const prompt =
        language === 'te'
          ? `${localizedCrop} పంటలో "${primaryDisease}" కోసం ఆచరణాత్మక నివారణ పద్ధతులు మరియు IPM చర్యలను సంక్షిప్తంగా బుల్లెట్ పాయింట్లలో ఇవ్వండి.`
          : `Provide concise, practical preventive and IPM steps for "${primaryDisease}" in ${cropLabel} as short bullet points.`

      try {
        const reply = await sendChatMessage({
          question: prompt,
          language,
          crop: cropLabel,
          diseaseContext: primaryDisease,
        })
        setPreventiveAdvice(reply.text || '')
        setPreventiveSources(reply.sources || [])
      } catch {
        lastFetchedKeyRef.current = ''
        setPreventiveError(
          language === 'te'
            ? 'నివారణ సూచనలను లోడ్ చేయలేకపోయాము. దయచేసి మళ్లీ ప్రయత్నించండి.'
            : 'Unable to load preventive advice right now. Please try again.'
        )
      } finally {
        setLoadingPreventive(false)
      }
    },
    [cropLabel, localizedCrop, primaryDisease, language, fetchKey]
  )

  useEffect(() => {
    if (!fetchKey) return
    if (lastFetchedKeyRef.current === fetchKey) return
    setPreventiveAdvice('')
    setPreventiveSources([])
    setPreventiveError('')
    fetchPreventiveMethods(false)
  }, [fetchKey, fetchPreventiveMethods])

  if (!result) return null

  const qualityMeta = getImageQualityMeta(result.imageQuality, language)
  const bulletLines = parseBulletLines(preventiveAdvice)

  const handleAskChatbot = () => {
    const symptomsText =
      visibleSymptoms.length > 0 ? visibleSymptoms.join(', ') : language === 'te' ? 'ప్రత్యేక లక్షణాలు లేవు' : 'none listed'

    const question =
      language === 'te'
        ? `నా ${localizedCrop} పంటలో "${primaryDisease}" అనుమానించబడింది (కనిపించే లక్షణాలు: ${symptomsText}). తదుపరి నివారణ మరియు చికిత్సా సూచనలు తెలపండి.`
        : `My ${cropLabel} scan indicates "${primaryDisease}" (visible symptoms: ${symptomsText}). What practical next steps and preventive care should I follow?`

    navigate('/chatbot', {
      state: {
        crop: cropLabel,
        diseaseContext: primaryDisease,
        prefillQuestion: question,
      },
    })
  }

  return (
    <div className="rounded-2xl border border-[#E6E2D3] bg-[#FAFAF5] shadow-xs p-5 sm:p-6 space-y-5">
      {/* Header with Uploaded Leaf Thumbnail */}
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#E6E2D3] pb-4">
        <div className="flex items-start gap-3.5 min-w-0 flex-1">
          {previewUrl ? (
            <img
              src={previewUrl}
              alt={result.imageName || localizedCrop}
              className="w-16 h-16 sm:w-20 sm:h-20 rounded-xl object-cover border border-[#E6E2D3] shrink-0"
            />
          ) : (
            <span
              aria-hidden="true"
              className="inline-flex w-16 h-16 sm:w-20 sm:h-20 items-center justify-center rounded-xl border border-[#E6E2D3] bg-[#E9F2EC] text-[#143A26] shrink-0"
            >
              <Leaf className="h-7 w-7" />
            </span>
          )}

          <div className="min-w-0">
            <span className="inline-block text-xs font-semibold uppercase tracking-wide text-[#2D6A4F] mb-1">
              {localizedCrop} • <span className="font-mono">{result.id}</span>
            </span>
            <h2 className="text-xl font-bold text-[#143A26] break-words">
              {primaryDisease || result.condition}
            </h2>
            <p className="mt-1 text-xs sm:text-sm text-gray-600">{result.date}</p>
          </div>
        </div>

        <ReportDownload
          report={{
            ...result,
            crop: cropLabel,
            cropName: cropLabel,
            issue: primaryDisease || result.condition,
            visible_symptoms: visibleSymptoms,
            possible_diseases: possibleDiseases,
            preventive_advice: bulletLines.length > 0 ? bulletLines : advisorySummary,
            sources: preventiveSources.length > 0 ? preventiveSources : result.sources || [],
            language,
          }}
          label={t.diagnosis.downloadPdf}
          variant="primary"
        />
      </div>

      {/* Image Quality Status Strip (replaces 0% • Low bar) */}
      <div className={`inline-flex w-full items-center gap-2 rounded-xl border px-4 py-2.5 text-xs sm:text-sm font-semibold ${qualityMeta.cls}`}>
        <Camera className="h-4 w-4 shrink-0" />
        <span>{qualityMeta.text}</span>
      </div>

      {advisorySummary && (
        <p className="text-sm leading-relaxed whitespace-pre-line text-gray-700 bg-white rounded-xl border border-[#E6E2D3] p-4">
          {advisorySummary}
        </p>
      )}

      {/* Visible Symptoms */}
      {visibleSymptoms.length > 0 && (
        <div>
          <h3 className="flex items-center gap-2 text-sm font-bold text-[#143A26] mb-2">
            <ListChecks className="h-4 w-4 text-[#1B4332]" />
            {language === 'te' ? 'కనిపించే లక్షణాలు' : 'Visible Symptoms'}
          </h3>
          <div className="flex flex-wrap gap-2">
            {visibleSymptoms.map((symptom, index) => (
              <span
                key={index}
                className="inline-flex items-center rounded-full border border-[#E6E2D3] bg-white px-3 py-1 text-xs font-medium text-gray-800"
              >
                {symptom}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Possible Diseases with Highlighted Primary Match */}
      {possibleDiseases.length > 0 && (
        <div>
          <h3 className="flex items-center gap-2 text-sm font-bold text-[#143A26] mb-2.5">
            <CheckCircle2 className="h-4 w-4 text-[#1B4332]" />
            {language === 'te' ? 'అనుమానిత వ్యాధులు' : 'Possible Diseases'}
          </h3>
          <ul className="space-y-2">
            {possibleDiseases.map((disease, index) =>
              index === 0 ? (
                <li
                  key={index}
                  className="flex flex-wrap items-center gap-2.5 text-sm leading-relaxed rounded-xl border border-[#D1FADF] border-l-4 border-l-[#1B4332] bg-[#ECFDF3] px-3.5 py-2.5 text-[#143A26] font-semibold"
                >
                  <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#1B4332] text-white text-xs font-bold">
                    1
                  </span>
                  <span className="flex-1 min-w-0">{disease}</span>
                  <span className="inline-flex items-center rounded-full bg-[#1B4332] px-2.5 py-0.5 text-[11px] font-semibold text-white">
                    {language === 'te' ? 'ప్రధాన సంభావ్యత' : 'Primary match'}
                  </span>
                </li>
              ) : (
                <li
                  key={index}
                  className="flex items-center gap-2.5 text-sm leading-relaxed rounded-xl border border-[#E6E2D3] bg-white px-3.5 py-2 text-gray-700"
                >
                  <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#E9F2EC] text-[#143A26] text-xs font-semibold">
                    {index + 1}
                  </span>
                  <span className="flex-1 min-w-0">{disease}</span>
                </li>
              )
            )}
          </ul>
        </div>
      )}

      {/* Auto-Fetched Preventive Methods Section */}
      <div className="rounded-xl border border-[#E6E2D3] bg-white p-4 space-y-2.5">
        <div className="flex items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-sm font-bold text-[#143A26]">
            <ShieldCheck className="h-4 w-4 text-[#1B4332]" />
            {language === 'te' ? 'నివారణ పద్ధతులు' : 'Preventive Methods'}
          </h3>
          {preventiveError && (
            <button
              type="button"
              onClick={() => fetchPreventiveMethods(true)}
              className="inline-flex items-center gap-1 rounded-lg border border-[#E6E2D3] bg-[#FAFAF5] px-2.5 py-1 text-xs font-semibold text-[#1B4332] hover:bg-[#E9F2EC] cursor-pointer"
            >
              <RefreshCw className="h-3 w-3" />
              {language === 'te' ? 'మళ్లీ ప్రయత్నించండి' : 'Retry'}
            </button>
          )}
        </div>

        {loadingPreventive ? (
          <div className="space-y-2 py-1" aria-busy="true">
            <div className="flex items-center gap-2 text-xs text-gray-500">
              <Loader2 className="h-3.5 w-3.5 animate-spin text-[#1B4332]" />
              <span>
                {language === 'te'
                  ? 'నివారణ మరియు IPM చర్యలు తీసుకుంటోంది...'
                  : 'Fetching preventive & IPM steps...'}
              </span>
            </div>
            <div className="h-3 w-5/6 rounded bg-[#E9F2EC] animate-pulse" />
            <div className="h-3 w-3/4 rounded bg-[#E9F2EC] animate-pulse" />
          </div>
        ) : preventiveError ? (
          <p className="text-xs text-red-700">{preventiveError}</p>
        ) : bulletLines.length > 0 ? (
          <ul className="list-disc list-inside space-y-1.5 text-xs sm:text-sm text-gray-700 leading-relaxed">
            {bulletLines.map((line, idx) => (
              <li key={idx}>{line}</li>
            ))}
          </ul>
        ) : null}
      </div>

      {/* Ask Chatbot About This Button */}
      <button
        type="button"
        onClick={handleAskChatbot}
        className="w-full h-11 inline-flex items-center justify-center gap-2 rounded-xl border border-[#1B4332]/25 bg-[#E9F2EC] text-sm font-semibold text-[#143A26] hover:bg-[#DCFCE7] transition-colors duration-150 cursor-pointer"
      >
        <MessageSquareText className="h-4 w-4" />
        <span>
          {language === 'te' ? 'దీని గురించి చాట్‌బాట్‌ను అడగండి' : 'Ask Chatbot About This'}
        </span>
      </button>

      {/* Muted Single-line Advisory Disclaimer Footer */}
      <p className="text-[11px] text-gray-500 border-t border-[#E6E2D3] pt-3 leading-snug">
        {language === 'te'
          ? 'AI నిర్ధారణ ప్రాథమిక సలహా మాత్రమే — తీవ్రమైన తెగుళ్లకు స్థానిక వ్యవసాయ అధికారిని సంప్రదించండి.'
          : 'AI diagnosis is for advisory guidance only — confirm severe outbreaks with a local agricultural officer.'}
      </p>
    </div>
  )
}
