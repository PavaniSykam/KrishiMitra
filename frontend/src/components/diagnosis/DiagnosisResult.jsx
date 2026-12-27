import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  AlertTriangle,
  CalendarClock,
  ChevronDown,
  ChevronUp,
  Eye,
  Info,
  Leaf,
  Loader2,
  MessageSquareText,
  ShieldCheck,
  Square,
  Volume2,
  Zap,
} from 'lucide-react'
import { localizeCropName, useLanguage } from '../../contexts/LanguageContext'
import { synthesizeSpeech } from '../../services/voiceService'
import { useSpeechOutput } from '../../hooks/useSpeechOutput'
import ReportDownload from '../reports/ReportDownload'

/**
 * Renders inline **bold** markdown cleanly without leaving raw asterisks.
 */
function renderFormattedText(text) {
  const raw = String(text || '')
  if (!raw.includes('**')) return raw

  const parts = raw.split(/(\*\*[^*]+\*\*)/g)
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return (
        <strong key={idx} className="font-bold text-[#143A26]">
          {part.slice(2, -2)}
        </strong>
      )
    }
    return <span key={idx}>{part.replaceAll('**', '')}</span>
  })
}

function stripMarkdown(text) {
  return String(text || '').replaceAll('**', '').trim()
}

function getSeverityMeta(rawSeverity, confidence, language) {
  const sev = String(rawSeverity || '').trim().toLowerCase()
  if (sev.includes('high') || sev.includes('severe') || sev.includes('ఎక్కువ')) {
    return {
      label: rawSeverity || (language === 'te' ? 'అధిక తీవ్రత' : 'High Severity'),
      cls: 'bg-red-50 border-red-200 text-red-800',
    }
  }
  if (sev.includes('low') || sev.includes('mild') || sev.includes('తక్కువ')) {
    return {
      label: rawSeverity || (language === 'te' ? 'తక్కువ తీవ్రత' : 'Low Severity'),
      cls: 'bg-[#ECFDF3] border-[#D1FADF] text-[#143A26]',
    }
  }
  if (sev) {
    return {
      label: rawSeverity,
      cls: 'bg-[#FEF6E0] border-[#F3DFA6] text-[#B45309]',
    }
  }
  if (confidence >= 70) {
    return {
      label: language === 'te' ? 'మధ్యస్థ–అధికం' : 'Moderate–High',
      cls: 'bg-[#FEF6E0] border-[#F3DFA6] text-[#B45309]',
    }
  }
  return {
    label: language === 'te' ? 'మధ్యస్థం' : 'Moderate',
    cls: 'bg-[#FEF6E0] border-[#F3DFA6] text-[#B45309]',
  }
}

function getConfidenceBadge(value, language) {
  const num = Number(value)
  if (Number.isNaN(num) || num <= 0) {
    return {
      label: language === 'te' ? 'ప్రాథమిక అంచనా' : 'Preliminary',
      cls: 'bg-[#F8F6EE] border-[#E6E2D3] text-gray-700',
    }
  }
  const pct = Math.max(0, Math.min(100, Math.round(num <= 1 ? num * 100 : num)))
  if (pct >= 80) {
    return {
      label: `${pct}% • ${language === 'te' ? 'అధికం' : 'High'}`,
      cls: 'bg-[#ECFDF3] border-[#D1FADF] text-[#143A26]',
    }
  }
  if (pct >= 50) {
    return {
      label: `${pct}% • ${language === 'te' ? 'మధ్యస్థం' : 'Moderate'}`,
      cls: 'bg-[#FEF6E0] border-[#F3DFA6] text-[#B45309]',
    }
  }
  return {
    label: `${pct}% • ${language === 'te' ? 'తక్కువ' : 'Low'}`,
    cls: 'bg-red-50 border-red-200 text-red-800',
  }
}

function stripVisibleSymptomsSection(summary) {
  if (!summary) return ''
  return String(summary)
    .split(/\n{2,}/)
    .filter(
      (block) =>
        !/^(Visible symptom observations|లక్షణాల పరిశీలన)\s*:/i.test(block.trim())
    )
    .join('\n\n')
    .trim()
}

function splitBulletsFromSummary(summary) {
  if (!summary) return []
  return stripVisibleSymptomsSection(summary)
    .split(/\r?\n+/)
    .map((line) => line.replace(/^[-*•\d.)]+\s*/, '').trim())
    .filter((line) => line.length > 0 && !line.endsWith(':'))
}

export default function DiagnosisResult({ result, previewUrl }) {
  const { t, language } = useLanguage()
  const navigate = useNavigate()
  const fallbackSpeech = useSpeechOutput()

  const [techOpen, setTechOpen] = useState(false)
  const [isReading, setIsReading] = useState(false)
  const [isLoadingAudio, setIsLoadingAudio] = useState(false)
  const audioRef = useRef(null)
  const objectUrlRef = useRef(null)
  const abortRef = useRef(null)

  const cleanupAudio = () => {
    if (abortRef.current) {
      abortRef.current.abort()
      abortRef.current = null
    }
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.src = ''
      audioRef.current = null
    }
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current)
      objectUrlRef.current = null
    }
  }

  useEffect(() => {
    return () => {
      cleanupAudio()
      fallbackSpeech.stop()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [result?.id])

  const cropLabel = result?.crop || result?.cropType || 'Crop'
  const localizedCrop = localizeCropName(cropLabel, language)
  const possibleDiseases = Array.isArray(result?.possibleDiseases) ? result.possibleDiseases : []
  const conditionName =
    result?.condition_name || possibleDiseases[0] || result?.condition || 'Crop Assessment'

  const summaryFallback = stripVisibleSymptomsSection(
    result?.advisorySummary || result?.summary || ''
  )
  const oneLineSummary =
    result?.one_line_summary ||
    (summaryFallback ? summaryFallback.split(/\r?\n+/)[0].trim() : '')

  // Block 2: What We See (graceful fallback to visibleSymptoms, never repeated at bottom)
  const whatWeSee = useMemo(() => {
    if (Array.isArray(result?.what_we_see) && result.what_we_see.length > 0) {
      return result.what_we_see.slice(0, 4)
    }
    if (Array.isArray(result?.visibleSymptoms) && result.visibleSymptoms.length > 0) {
      return result.visibleSymptoms.slice(0, 4)
    }
    return []
  }, [result?.what_we_see, result?.visibleSymptoms])

  // Block 3: Immediate Actions
  const immediateActions = useMemo(() => {
    if (Array.isArray(result?.immediate_actions) && result.immediate_actions.length > 0) {
      return result.immediate_actions
    }
    return splitBulletsFromSummary(summaryFallback).slice(0, 3)
  }, [result?.immediate_actions, summaryFallback])

  // Block 4: Treatment & Spray Schedule
  const treatmentSchedule = result?.treatment_schedule || null
  const sprayNote = treatmentSchedule?.spray_note || ''
  const treatmentOptions = Array.isArray(treatmentSchedule?.options)
    ? treatmentSchedule.options
    : []

  // Block 5: Prevention for Next Season
  const preventionSteps = useMemo(() => {
    if (Array.isArray(result?.prevention_steps) && result.prevention_steps.length > 0) {
      return result.prevention_steps.slice(0, 4)
    }
    return []
  }, [result?.prevention_steps])

  // Block 6: Technical Details & Other Possibilities
  const technicalDetails = result?.technical_details || {}
  const growthStageNote = technicalDetails.growth_stage_note || ''
  const alternativeCauses = Array.isArray(technicalDetails.alternative_causes)
    ? technicalDetails.alternative_causes
    : []
  const disclaimerText =
    technicalDetails.disclaimer ||
    result?.disclaimer ||
    (language === 'te'
      ? 'AI నిర్ధారణ ప్రాథమిక సలహా మాత్రమే — తీవ్రమైన తెగుళ్లకు స్థానిక వ్యవసాయ అధికారిని సంప్రదించండి.'
      : 'AI diagnosis is for advisory guidance only — confirm severe outbreaks with a local agricultural officer.')

  if (!result) return null

  const confidenceBadge = getConfidenceBadge(result.confidence, language)
  const severityMeta = getSeverityMeta(result.severity, Number(result.confidence) || 0, language)

  const handleToggleListen = async () => {
    if (isReading || isLoadingAudio || fallbackSpeech.isSpeaking) {
      cleanupAudio()
      fallbackSpeech.stop()
      setIsReading(false)
      setIsLoadingAudio(false)
      return
    }

    const parts = [oneLineSummary, ...immediateActions.map(stripMarkdown)].filter(Boolean)
    const speechText = parts.join('. ')
    if (!speechText) return

    const controller = new AbortController()
    abortRef.current = controller
    setIsLoadingAudio(true)

    try {
      const blob = await synthesizeSpeech(speechText, language, controller.signal)
      if (controller.signal.aborted) return

      const url = URL.createObjectURL(blob)
      objectUrlRef.current = url
      const audio = new Audio(url)
      audioRef.current = audio

      audio.onended = () => {
        cleanupAudio()
        setIsReading(false)
      }
      audio.onerror = () => {
        cleanupAudio()
        setIsReading(false)
      }

      setIsLoadingAudio(false)
      setIsReading(true)
      await audio.play()
    } catch (err) {
      if (err?.name !== 'AbortError') {
        cleanupAudio()
        setIsLoadingAudio(false)
        // Graceful fallback to browser speech synthesis if backend /tts is unreachable
        fallbackSpeech.speak(speechText, result.id || 'diagnosis', language)
      }
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null
      }
    }
  }

  const speakingActive = isReading || fallbackSpeech.isSpeaking

  const handleAskChatbot = () => {
    const question =
      language === 'te'
        ? `నా ${localizedCrop} పంటలో "${conditionName}" గురించి తదుపరి నివారణ మరియు చికిత్సా సూచనలు తెలపండి.`
        : `My ${cropLabel} scan indicates "${conditionName}". What practical next steps and preventive care should I follow?`

    navigate('/chatbot', {
      state: {
        crop: cropLabel,
        diseaseContext: conditionName,
        prefillQuestion: question,
      },
    })
  }

  return (
    <div className="space-y-4">
      {/* 1. Top Header Card */}
      <section className="rounded-2xl border border-[#E6E2D3] bg-white shadow-xs p-5 space-y-4">
        <div className="flex items-start gap-3.5">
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

          <div className="min-w-0 flex-1 space-y-1.5">
            <p className="text-xs font-semibold uppercase tracking-wide text-[#2D6A4F]">
              {localizedCrop} • <span className="font-mono">{result.id}</span> • {result.date}
            </p>
            <h2 className="text-xl sm:text-2xl font-bold text-[#143A26] leading-tight break-words">
              {conditionName}
            </h2>
            <div className="flex flex-wrap items-center gap-2 pt-0.5">
              <span
                className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${confidenceBadge.cls}`}
              >
                {confidenceBadge.label}
              </span>
              <span
                className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${severityMeta.cls}`}
              >
                {severityMeta.label}
              </span>
            </div>
          </div>
        </div>

        {oneLineSummary && (
          <p className="text-sm sm:text-base text-gray-800 leading-relaxed">
            {renderFormattedText(oneLineSummary)}
          </p>
        )}

        {/* Side-by-side Listen & Download PDF Buttons */}
        <div className="flex flex-wrap items-center gap-2.5 pt-1">
          <button
            type="button"
            onClick={handleToggleListen}
            disabled={isLoadingAudio}
            className={`inline-flex h-10 flex-1 sm:flex-initial items-center justify-center gap-2 rounded-xl border px-4 text-sm font-semibold transition-colors duration-150 cursor-pointer disabled:opacity-60 ${
              speakingActive
                ? 'bg-[#FEF6E0] border-[#D97706] text-[#92400E]'
                : 'bg-[#E9F2EC] border-[#1B4332]/20 text-[#143A26] hover:bg-[#DCFCE7]'
            }`}
          >
            {isLoadingAudio ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : speakingActive ? (
              <Square className="h-3.5 w-3.5 fill-current" />
            ) : (
              <Volume2 className="h-4 w-4" />
            )}
            <span>
              {speakingActive
                ? language === 'te'
                  ? 'ఆపండి'
                  : 'Stop'
                : language === 'te'
                  ? 'వినండి'
                  : 'Listen'}
            </span>
          </button>

          <ReportDownload
            report={{
              ...result,
              crop: cropLabel,
              cropName: cropLabel,
              issue: conditionName,
              visible_symptoms: whatWeSee,
              possible_diseases: possibleDiseases,
              preventive_advice:
                preventionSteps.length > 0
                  ? preventionSteps
                  : immediateActions.map(stripMarkdown),
              sources: result.sources || [],
              language,
            }}
            label={t.diagnosis.downloadPdf}
            variant="primary"
          />
        </div>
      </section>

      {/* 2. What We See (Neutral Card) */}
      {whatWeSee.length > 0 && (
        <section className="rounded-2xl border border-[#E6E2D3] bg-[#FAFAF5] p-5 space-y-2.5">
          <h3 className="flex items-center gap-2 text-sm font-bold text-[#143A26]">
            <Eye className="h-4 w-4 text-[#2D6A4F]" />
            <span>{language === 'te' ? 'మేము గమనించినవి' : 'What We See'}</span>
          </h3>
          <ul className="list-disc list-inside space-y-1.5 text-sm text-gray-800 leading-relaxed">
            {whatWeSee.map((item, idx) => (
              <li key={idx}>{renderFormattedText(item)}</li>
            ))}
          </ul>
        </section>
      )}

      {/* 3. What to Do Right Now (Highlighted Amber/Green Callout Box) */}
      {immediateActions.length > 0 && (
        <section className="rounded-2xl border border-[#F3DFA6] border-l-4 border-l-[#D97706] bg-[#FEF6E0]/75 p-5 space-y-2.5">
          <h3 className="flex items-center gap-2 text-sm font-bold text-[#92400E]">
            <Zap className="h-4 w-4 text-[#D97706]" />
            <span>{language === 'te' ? 'ఇప్పుడే చేయాల్సినవి' : 'What to Do Right Now'}</span>
          </h3>
          <ul className="space-y-2 text-sm text-[#1C241E] leading-relaxed">
            {immediateActions.map((action, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#D97706] text-white text-xs font-bold mt-0.5">
                  {idx + 1}
                </span>
                <span>{renderFormattedText(action)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* 4. Treatment & Spray Schedule */}
      {(sprayNote || treatmentOptions.length > 0) && (
        <section className="rounded-2xl border border-[#E6E2D3] bg-white shadow-xs p-5 space-y-3.5">
          <h3 className="flex items-center gap-2 text-sm font-bold text-[#143A26]">
            <CalendarClock className="h-4 w-4 text-[#1B4332]" />
            <span>
              {language === 'te' ? 'చికిత్స & పిచికారీ పట్టిక' : 'Treatment & Spray Schedule'}
            </span>
          </h3>

          {sprayNote && (
            <div className="flex items-start gap-2 rounded-xl border border-[#DBEAFE] bg-[#EFF6FF] px-3.5 py-2.5 text-xs sm:text-sm text-[#1E3A8A]">
              <Info className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{renderFormattedText(sprayNote)}</span>
            </div>
          )}

          {treatmentOptions.length > 0 && (
            <div className="overflow-x-auto rounded-xl border border-[#E6E2D3]">
              <table className="w-full text-left border-collapse text-xs sm:text-sm">
                <thead>
                  <tr className="bg-[#F8F6EE] border-b border-[#E6E2D3] text-[11px] font-semibold uppercase tracking-wide text-gray-600">
                    <th className="px-3.5 py-2.5">
                      {language === 'te' ? 'ఉద్దేశ్యం' : 'Purpose'}
                    </th>
                    <th className="px-3.5 py-2.5">
                      {language === 'te' ? 'సిఫార్సు చేసిన మందు' : 'Recommended Input'}
                    </th>
                    <th className="px-3.5 py-2.5">
                      {language === 'te' ? 'వ్యవధి (రోజులు)' : 'Duration & Interval (Days)'}
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E6E2D3]/80">
                  {treatmentOptions.map((opt, idx) => (
                    <tr key={idx} className="bg-white">
                      <td className="px-3.5 py-2.5 font-medium text-[#143A26]">
                        {opt.purpose || '—'}
                      </td>
                      <td className="px-3.5 py-2.5 text-gray-800">
                        {opt.recommended_input || opt.input || '—'}
                      </td>
                      <td className="px-3.5 py-2.5 text-gray-700 whitespace-nowrap">
                        {opt.duration_interval || opt.duration || opt.interval || '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* 5. Prevention for Next Season (Light Green Card) */}
      {preventionSteps.length > 0 && (
        <section className="rounded-2xl border border-[#D1FADF] bg-[#ECFDF3] p-5 space-y-2.5">
          <h3 className="flex items-center gap-2 text-sm font-bold text-[#143A26]">
            <ShieldCheck className="h-4 w-4 text-[#1B4332]" />
            <span>
              {language === 'te'
                ? 'తదుపరి సీజన్ కోసం నివారణ చర్యలు'
                : 'Prevention for Next Season'}
            </span>
          </h3>
          <ul className="list-disc list-inside space-y-1.5 text-sm text-[#1C241E] leading-relaxed">
            {preventionSteps.map((step, idx) => (
              <li key={idx}>{renderFormattedText(step)}</li>
            ))}
          </ul>
        </section>
      )}

      {/* 6. Collapsible Accordion — Technical Details & Other Possibilities */}
      <section className="rounded-2xl border border-[#E6E2D3] bg-white shadow-xs overflow-hidden">
        <button
          type="button"
          onClick={() => setTechOpen((prev) => !prev)}
          className="w-full px-5 py-3.5 flex items-center justify-between gap-2 text-left text-sm font-semibold text-[#143A26] hover:bg-[#FAFAF5] transition-colors cursor-pointer"
          aria-expanded={techOpen}
        >
          <span>
            {language === 'te'
              ? 'సాంకేతిక వివరాలు & ఇతర అవకాశాలు'
              : 'Technical Details & Other Possibilities'}
          </span>
          {techOpen ? (
            <ChevronUp className="h-4 w-4 shrink-0" />
          ) : (
            <ChevronDown className="h-4 w-4 shrink-0" />
          )}
        </button>

        {techOpen && (
          <div className="px-5 py-4 border-t border-[#E6E2D3] bg-[#FAFAF5] space-y-4 text-sm">
            {possibleDiseases.length > 0 && (
              <div>
                <p className="text-xs font-bold uppercase tracking-wide text-gray-500 mb-2">
                  {language === 'te' ? 'అనుమానిత వ్యాధులు' : 'Possible Diseases'}
                </p>
                <ul className="space-y-1.5">
                  {possibleDiseases.map((disease, idx) => (
                    <li key={idx} className="flex flex-wrap items-center gap-2 text-gray-800">
                      <span
                        className={`inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                          idx === 0
                            ? 'bg-[#1B4332] text-white'
                            : 'bg-[#E9F2EC] text-[#143A26]'
                        }`}
                      >
                        {idx === 0
                          ? language === 'te'
                            ? 'ప్రధానం'
                            : 'Primary'
                          : language === 'te'
                            ? 'ఇతరం'
                            : 'Secondary'}
                      </span>
                      <span>{disease}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {growthStageNote && (
              <div>
                <p className="text-xs font-bold uppercase tracking-wide text-gray-500 mb-1">
                  {language === 'te' ? 'పెరుగుదల దశ గమనిక' : 'Growth Stage Note'}
                </p>
                <p className="text-gray-700 leading-relaxed">{growthStageNote}</p>
              </div>
            )}

            {alternativeCauses.length > 0 && (
              <div>
                <p className="text-xs font-bold uppercase tracking-wide text-gray-500 mb-1">
                  {language === 'te' ? 'ఇతర కారణాలు' : 'Alternative Causes'}
                </p>
                <ul className="list-disc list-inside text-gray-700 space-y-1">
                  {alternativeCauses.map((cause, idx) => (
                    <li key={idx}>{cause}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="flex items-start gap-2 rounded-xl border border-[#F3DFA6] bg-[#FEF6E0] px-3.5 py-2.5 text-xs text-[#92400E]">
              <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-[#D97706]" />
              <span>{disclaimerText}</span>
            </div>

            <button
              type="button"
              onClick={handleAskChatbot}
              className="w-full h-10 inline-flex items-center justify-center gap-2 rounded-xl border border-[#1B4332]/25 bg-white text-xs sm:text-sm font-semibold text-[#143A26] hover:bg-[#E9F2EC] transition-colors cursor-pointer"
            >
              <MessageSquareText className="h-4 w-4" />
              <span>
                {language === 'te'
                  ? 'దీని గురించి చాట్‌బాట్‌ను అడగండి'
                  : 'Ask Chatbot About This'}
              </span>
            </button>
          </div>
        )}
      </section>
    </div>
  )
}
