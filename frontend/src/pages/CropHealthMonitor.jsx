import { useEffect, useState } from 'react'
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  MinusCircle,
  PlusCircle,
  TrendingDown,
  TrendingUp,
} from 'lucide-react'
import { useAuth } from '../contexts/authContextStore'
import { useLanguage } from '../contexts/languageUtils'
import { useToast } from '../components/common/toastContext'
import {
  analyzeCropHealthTrend,
  fetchDiagnosisHistory,
  saveDiagnosisRecord,
} from '../services/historyService'

const TREND_BADGE_STYLES = {
  improving: 'bg-[#ECFDF3] border-[#86EFAC] text-[#166534]',
  stable: 'bg-[#EFF6FF] border-[#93C5FD] text-[#1E40AF]',
  worsening: 'bg-red-50 border-red-300 text-red-900',
  insufficient_history: 'bg-[#F8F6EE] border-[#E6E2D3] text-gray-700',
}

const COMMON_CROPS = ['Rice', 'Tomato', 'Chilli', 'Cotton', 'Maize', 'Groundnut']

export default function CropHealthMonitor() {
  const { user } = useAuth()
  const { language, t } = useLanguage()
  const { showToast } = useToast()
  const hm = t.healthMonitor

  const [selectedCrop, setSelectedCrop] = useState(user?.primaryCrops?.[0] || 'Tomato')
  const [records, setRecords] = useState([])
  const [analysis, setAnalysis] = useState(null)
  const [isLoadingHistory, setIsLoadingHistory] = useState(true)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState('')

  const [newSymptomsInput, setNewSymptomsInput] = useState('')
  const [newStage, setNewStage] = useState('Vegetative')
  const [showAddForm, setShowAddForm] = useState(false)

  const refreshHistory = async (cropName) => {
    setError('')
    setIsLoadingHistory(true)
    try {
      const data = await fetchDiagnosisHistory({ crop: cropName })
      setRecords(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err?.message || hm.loadError)
      setRecords([])
    } finally {
      setIsLoadingHistory(false)
    }
  }

  useEffect(() => {
    let active = true
    fetchDiagnosisHistory({ crop: selectedCrop })
      .then((data) => {
        if (active) {
          setRecords(Array.isArray(data) ? data : [])
          setError('')
        }
      })
      .catch((err) => {
        if (active) {
          setError(err?.message || hm.loadError)
          setRecords([])
        }
      })
      .finally(() => {
        if (active) setIsLoadingHistory(false)
      })
    return () => {
      active = false
    }
  }, [selectedCrop, hm.loadError])

  const handleAnalyzeTrend = async () => {
    setError('')
    setIsAnalyzing(true)
    try {
      const result = await analyzeCropHealthTrend({
        crop: selectedCrop,
        preferredLanguage: language,
      })
      setAnalysis(result)
    } catch (err) {
      const msg = err?.message || hm.analyzeError
      setError(msg)
      showToast(msg, 'error')
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleAddRecord = async (e) => {
    e.preventDefault()
    const parsedSymptoms = newSymptomsInput
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
    if (parsedSymptoms.length === 0) {
      setError(hm.symptomsRequired)
      return
    }
    setError('')
    setIsSaving(true)
    try {
      await saveDiagnosisRecord({
        crop: selectedCrop,
        growthStage: newStage,
        visibleSymptoms: parsedSymptoms,
        language,
      })
      setNewSymptomsInput('')
      setShowAddForm(false)
      showToast(hm.savedToast, 'success')
      await refreshHistory(selectedCrop)
    } catch (err) {
      const msg = err?.message || hm.saveError
      setError(msg)
      showToast(msg, 'error')
    } finally {
      setIsSaving(false)
    }
  }

  const renderTrendIcon = (trend) => {
    if (trend === 'improving') return <TrendingUp className="h-4 w-4" />
    if (trend === 'worsening') return <TrendingDown className="h-4 w-4" />
    return <Activity className="h-4 w-4" />
  }

  return (
    <div className="space-y-6">
      <header className="rounded-2xl border border-[#E6E2D3] bg-white p-5 sm:p-6 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-start gap-3.5">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#E9F2EC] text-[#1B4332]">
              <Activity className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-[#1C241E]">{hm.title}</h1>
              <p className="mt-1 text-sm text-gray-600 leading-relaxed">{hm.subtitle}</p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setShowAddForm((prev) => !prev)}
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-[#1B4332] bg-white px-4 py-2 text-sm font-semibold text-[#1B4332] hover:bg-[#E9F2EC] transition-colors cursor-pointer shrink-0"
          >
            <PlusCircle className="h-4 w-4" />
            <span>{hm.logCheckupBtn}</span>
          </button>
        </div>

        <div className="mt-5 flex flex-col sm:flex-row sm:items-end gap-3">
          <div className="w-full sm:w-64">
            <label htmlFor="hm-crop-select" className="block text-xs font-semibold text-[#1B4332] mb-1.5">
              {hm.cropLabel}
            </label>
            <select
              id="hm-crop-select"
              value={selectedCrop}
              onChange={(e) => {
                setIsLoadingHistory(true)
                setSelectedCrop(e.target.value)
                setAnalysis(null)
              }}
              className="w-full rounded-xl border border-[#E6E2D3] bg-[#F8F6EE]/50 px-3.5 py-2.5 text-sm text-[#1C241E] focus:border-[#1B4332] focus:bg-white focus:outline-none"
            >
              {COMMON_CROPS.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            onClick={handleAnalyzeTrend}
            disabled={isAnalyzing || isLoadingHistory}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#143326] disabled:opacity-60 transition-colors cursor-pointer"
          >
            {isAnalyzing ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>{hm.analyzingBtn}</span>
              </>
            ) : (
              <>
                <Activity className="h-4 w-4" />
                <span>{hm.analyzeBtn}</span>
              </>
            )}
          </button>
        </div>

        {showAddForm && (
          <form onSubmit={handleAddRecord} className="mt-4 pt-4 border-t border-[#E6E2D3] grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="sm:col-span-2">
              <label htmlFor="hm-symptoms" className="block text-xs font-semibold text-[#1B4332] mb-1">
                {hm.symptomsInputLabel}
              </label>
              <input
                id="hm-symptoms"
                type="text"
                value={newSymptomsInput}
                onChange={(e) => setNewSymptomsInput(e.target.value)}
                placeholder={hm.symptomsPlaceholder}
                className="w-full rounded-xl border border-[#E6E2D3] bg-[#F8F6EE]/50 px-3.5 py-2 text-sm focus:border-[#1B4332] focus:bg-white focus:outline-none"
              />
            </div>
            <div className="flex items-end gap-2">
              <select
                value={newStage}
                onChange={(e) => setNewStage(e.target.value)}
                className="w-full rounded-xl border border-[#E6E2D3] bg-[#F8F6EE]/50 px-3 py-2 text-sm focus:border-[#1B4332] focus:outline-none"
              >
                <option value="Seedling">Seedling</option>
                <option value="Vegetative">Vegetative</option>
                <option value="Flowering">Flowering</option>
                <option value="Fruiting">Fruiting</option>
              </select>
              <button
                type="submit"
                disabled={isSaving}
                className="rounded-xl bg-[#1B4332] px-4 py-2 text-sm font-semibold text-white hover:bg-[#143326] disabled:opacity-60 cursor-pointer shrink-0"
              >
                {isSaving ? '...' : hm.saveBtn}
              </button>
            </div>
          </form>
        )}

        {error && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2.5 rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-900"
          >
            <AlertCircle className="h-4 w-4 mt-0.5 shrink-0 text-red-600" />
            <span>{error}</span>
          </div>
        )}
      </header>

      {analysis && (
        <div className="space-y-5">
          <section className="rounded-2xl border border-[#E6E2D3] bg-white p-5 sm:p-6 shadow-xs space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold text-[#1C241E]">{hm.trendSectionTitle}</h2>
              <span
                className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-bold uppercase ${
                  TREND_BADGE_STYLES[analysis.trend] || TREND_BADGE_STYLES.insufficient_history
                }`}
              >
                {renderTrendIcon(analysis.trend)}
                <span>{hm.trends[analysis.trend] || analysis.trend}</span>
              </span>
            </div>

            <p className="text-sm text-gray-700 leading-relaxed">{analysis.ai_explanation}</p>

            {analysis.recommended_actions?.length > 0 && (
              <div className="rounded-xl bg-[#F8F6EE] p-4 border border-[#E6E2D3]/70">
                <h3 className="text-xs font-bold uppercase tracking-wide text-[#1B4332]">
                  {hm.actionsTitle}
                </h3>
                <ul className="mt-2 space-y-1.5 list-disc list-inside text-sm text-gray-700">
                  {analysis.recommended_actions.map((act, idx) => (
                    <li key={idx}>{act}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          {analysis.symptom_comparison && (
            <section className="rounded-2xl border border-[#E6E2D3] bg-white p-5 sm:p-6 shadow-xs space-y-4">
              <h2 className="text-lg font-bold text-[#1C241E]">{hm.comparisonTitle}</h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                <div className="rounded-xl border border-red-200 bg-red-50/60 p-4">
                  <div className="flex items-center gap-1.5 font-semibold text-red-900">
                    <PlusCircle className="h-4 w-4" />
                    <span>{hm.newSymptoms}</span>
                  </div>
                  <ul className="mt-2 space-y-1 text-xs text-red-950 list-disc list-inside">
                    {analysis.symptom_comparison.new_symptoms?.length > 0
                      ? analysis.symptom_comparison.new_symptoms.map((s, i) => <li key={i}>{s}</li>)
                      : <li>—</li>}
                  </ul>
                </div>

                <div className="rounded-xl border border-[#D97706]/35 bg-[#FEF6E0]/70 p-4">
                  <div className="flex items-center gap-1.5 font-semibold text-amber-950">
                    <MinusCircle className="h-4 w-4" />
                    <span>{hm.persistentSymptoms}</span>
                  </div>
                  <ul className="mt-2 space-y-1 text-xs text-amber-950 list-disc list-inside">
                    {analysis.symptom_comparison.persistent_symptoms?.length > 0
                      ? analysis.symptom_comparison.persistent_symptoms.map((s, i) => <li key={i}>{s}</li>)
                      : <li>—</li>}
                  </ul>
                </div>

                <div className="rounded-xl border border-[#86EFAC] bg-[#ECFDF3]/70 p-4">
                  <div className="flex items-center gap-1.5 font-semibold text-[#166534]">
                    <CheckCircle2 className="h-4 w-4" />
                    <span>{hm.resolvedSymptoms}</span>
                  </div>
                  <ul className="mt-2 space-y-1 text-xs text-[#166534] list-disc list-inside">
                    {analysis.symptom_comparison.resolved_symptoms?.length > 0
                      ? analysis.symptom_comparison.resolved_symptoms.map((s, i) => <li key={i}>{s}</li>)
                      : <li>—</li>}
                  </ul>
                </div>
              </div>
            </section>
          )}

          <section className="rounded-2xl border border-[#D97706]/40 bg-[#FEF6E0] p-4 text-xs sm:text-sm text-amber-950">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0 text-[#D97706]" />
              <div className="space-y-1">
                <p className="font-semibold">{analysis.disclaimer}</p>
                {analysis.expert_consultation_note && <p>{analysis.expert_consultation_note}</p>}
              </div>
            </div>
          </section>
        </div>
      )}

      {/* Timeline */}
      <section className="rounded-2xl border border-[#E6E2D3] bg-white p-5 sm:p-6 shadow-xs">
        <div className="flex items-center gap-2 mb-4">
          <Clock className="h-5 w-5 text-[#1B4332]" />
          <h2 className="text-lg font-bold text-[#1C241E]">
            {hm.timelineTitle} ({records.length})
          </h2>
        </div>

        {isLoadingHistory ? (
          <div className="flex items-center gap-2 text-sm text-gray-600 py-6">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>{hm.loadingHistory}</span>
          </div>
        ) : records.length === 0 ? (
          <p className="text-sm text-gray-600 py-4">{hm.emptyHistory}</p>
        ) : (
          <ol className="relative border-l-2 border-[#E6E2D3] ml-2.5 space-y-5 pl-5">
            {records.map((rec) => (
              <li key={rec.id || rec.created_at} className="relative">
                <span className="absolute -left-[27px] top-1.5 h-3 w-3 rounded-full bg-[#1B4332] ring-4 ring-white" />
                <div className="rounded-xl border border-[#E6E2D3] bg-[#F8F6EE]/50 p-4 space-y-1.5">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-gray-500">
                    <span className="font-semibold text-[#1B4332]">
                      {rec.crop} • {rec.growth_stage}
                    </span>
                    <span>{rec.created_at}</span>
                  </div>
                  <p className="text-sm text-[#1C241E]">
                    <span className="font-medium">{hm.observedLabel}:</span>{' '}
                    {rec.visible_symptoms?.length ? rec.visible_symptoms.join(', ') : '—'}
                  </p>
                  {rec.possible_diseases?.length > 0 && (
                    <p className="text-xs text-gray-600">
                      <span className="font-medium">{hm.possibleLabel}:</span>{' '}
                      {rec.possible_diseases.join(', ')}
                    </p>
                  )}
                </div>
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  )
}
