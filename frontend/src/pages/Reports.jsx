import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { GitCompare, Loader2, ScanSearch, Search, X } from 'lucide-react'
import cardReportsImg from '../assets/card-reports.png'
import {
  localizeCropName,
  localizeIssueText,
  useLanguage,
} from '../contexts/LanguageContext'
import { getUserReports } from '../services/reportService'
import ConfidenceIndicator from '../components/diagnosis/ConfidenceIndicator'
import ReportDownload from '../components/reports/ReportDownload'
import HistoryComparison from '../components/history/HistoryComparison'

const FILTER_PILLS = [
  { value: 'All', label: { en: 'All', te: 'అన్నీ' } },
  { value: 'Tomato', label: { en: 'Tomato', te: 'టమాటా' } },
  { value: 'Chili', label: { en: 'Chilli', te: 'మిర్చి' } },
  { value: 'Cotton', label: { en: 'Cotton', te: 'పత్తి' } },
]

export default function Reports() {
  const { t, language } = useLanguage()
  const [reports, setReports] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')
  const [errorStatus, setErrorStatus] = useState(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [cropFilter, setCropFilter] = useState('All')
  const [activeTab, setActiveTab] = useState('list') // 'list' | 'compare'
  const [selectedIds, setSelectedIds] = useState([])

  useEffect(() => {
    let active = true
    setIsLoading(true)
    setError('')
    setErrorStatus(null)
    getUserReports()
      .then((data) => {
        if (active) setReports(data)
      })
      .catch((err) => {
        if (!active) return
        setErrorStatus(err?.status || null)
        setError(err?.message || t.reports.loadError)
        if (Array.isArray(err?.fallbackItems)) {
          setReports(err.fallbackItems)
        }
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => {
      active = false
    }
  }, [t.reports.loadError])

  const filteredReports = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    return reports.filter((report) => {
      const normalizedCrop =
        String(report.cropName || '').toLowerCase() === 'chilli'
          ? 'Chili'
          : report.cropName
      const matchesCrop = cropFilter === 'All' || normalizedCrop === cropFilter
      const matchesQuery =
        !q ||
        String(report.cropName || '').toLowerCase().includes(q) ||
        String(report.issue || '').toLowerCase().includes(q) ||
        String(report.id || '').toLowerCase().includes(q)
      return matchesCrop && matchesQuery
    })
  }, [reports, searchQuery, cropFilter])

  const selectedReports = useMemo(
    () => reports.filter((r) => selectedIds.includes(r.id)),
    [reports, selectedIds]
  )

  const toggleSelect = (id) => {
    setSelectedIds((prev) => {
      if (prev.includes(id)) return prev.filter((item) => item !== id)
      if (prev.length >= 2) return prev
      return [...prev, id]
    })
  }

  const handleOpenCompare = () => {
    setActiveTab('compare')
  }

  const handleBackToList = () => {
    setActiveTab('list')
  }

  return (
    <div className="space-y-6">
      {/* Header & View Toggle */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#143A26]">{t.reports.title}</h1>
          <p className="mt-1 text-sm text-gray-600">{t.reports.subtitle}</p>
        </div>

        <div className="inline-flex rounded-xl border border-[#E6E2D3] bg-white p-1 self-start sm:self-center shadow-xs">
          <button
            type="button"
            onClick={() => setActiveTab('list')}
            className={`px-3.5 py-2 text-xs sm:text-sm font-semibold rounded-lg transition-colors duration-150 cursor-pointer ${
              activeTab === 'list'
                ? 'bg-[#1B4332] text-white'
                : 'text-gray-700 hover:bg-[#F8F6EE]'
            }`}
          >
            {t.nav.reports}
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('compare')}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2 text-xs sm:text-sm font-semibold rounded-lg transition-colors duration-150 cursor-pointer ${
              activeTab === 'compare'
                ? 'bg-[#1B4332] text-white'
                : 'text-gray-700 hover:bg-[#F8F6EE]'
            }`}
          >
            <GitCompare className="h-3.5 w-3.5" />
            <span>{language === 'te' ? 'స్కాన్‌లను పోల్చండి' : 'Compare Scans'}</span>
          </button>
        </div>
      </div>

      {/* Comparison Mode */}
      {activeTab === 'compare' ? (
        selectedReports.length === 2 ? (
          <HistoryComparison reports={selectedReports} onBack={handleBackToList} />
        ) : reports.length < 2 ? (
          <div className="rounded-2xl border border-dashed border-[#C5BEA5] bg-white/90 p-10 sm:p-12 text-center space-y-3">
            <img
              src={cardReportsImg}
              alt=""
              className="w-28 h-28 object-contain mx-auto"
            />
            <h2 className="text-base font-bold text-[#143A26]">
              {language === 'te'
                ? 'పోల్చడానికి కనీసం 2 స్కాన్‌లు అవసరం'
                : 'Run another diagnosis to compare scans'}
            </h2>
            <p className="text-sm text-gray-600 max-w-md mx-auto">
              {language === 'te'
                ? 'కాలక్రమేణా పంట ఆరోగ్య మార్పులను పక్కపక్కనే చూడటానికి కనీసం రెండు పంట నిర్ధారణ నివేదికలు సేవ్ చేసి ఉండాలి.'
                : 'You need at least 2 saved diagnosis reports to unlock side-by-side health comparison.'}
            </p>
            <Link
              to="/diagnosis"
              className="mt-2 inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-[#1B4332] px-5 text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150"
            >
              <ScanSearch className="h-4 w-4" />
              <span>{t.diagnosis.title}</span>
            </Link>
          </div>
        ) : (
          <div className="rounded-2xl border border-[#E6E2D3] bg-[#FAFAF5] p-8 text-center space-y-3">
            <GitCompare className="h-8 w-8 text-[#1B4332] mx-auto" />
            <h2 className="text-base font-bold text-[#143A26]">
              {language === 'te'
                ? 'పోల్చడానికి 2 నివేదికలను ఎంచుకోండి'
                : 'Select 2 reports from the list to compare'}
            </h2>
            <p className="text-sm text-gray-600">
              {language === 'te'
                ? 'ప్రస్తుతం ఎంచుకున్నవి'
                : 'Currently selected'}
              : <strong>{selectedIds.length} / 2</strong>
            </p>
            <button
              type="button"
              onClick={handleBackToList}
              className="inline-flex h-10 items-center justify-center rounded-xl bg-[#1B4332] px-4 text-sm font-semibold text-white hover:bg-[#143326] cursor-pointer"
            >
              {language === 'te' ? 'నివేదికల జాబితాకు వెళ్ళండి' : 'Go to Reports List'}
            </button>
          </div>
        )
      ) : (
        <>
          {/* Search & Crop Filter Pills */}
          <div className="rounded-2xl border border-[#E6E2D3] bg-white/90 backdrop-blur-sm shadow-xs p-4 space-y-3">
            <div className="relative">
              <Search className="h-4 w-4 text-gray-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={t.reports.searchPlaceholder}
                className="w-full h-11 rounded-xl border border-[#E6E2D3] bg-[#FAFAF5] pl-10 pr-4 text-sm text-gray-900 placeholder:text-gray-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#1B4332]/25 focus:border-[#1B4332]"
              />
            </div>

            <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Crop filter">
              {FILTER_PILLS.map((pill) => {
                const active = cropFilter === pill.value
                return (
                  <button
                    key={pill.value}
                    type="button"
                    onClick={() => setCropFilter(pill.value)}
                    className={`rounded-full border px-3.5 py-1.5 text-xs sm:text-sm font-medium transition-colors duration-150 cursor-pointer ${
                      active
                        ? 'bg-[#1B4332] border-[#1B4332] text-white'
                        : 'bg-[#FAFAF5] border-[#E6E2D3] text-gray-700 hover:border-[#C5BEA5]'
                    }`}
                  >
                    {pill.label[language] || pill.label.en}
                  </button>
                )
              })}
            </div>
          </div>

          {/* Selection Action Bar */}
          {selectedIds.length > 0 && (
            <div className="rounded-2xl border border-[#D1FADF] bg-[#ECFDF3] px-4 py-3 flex flex-wrap items-center justify-between gap-3">
              <p className="text-sm font-semibold text-[#143A26]">
                {language === 'te'
                  ? `ఎంచుకున్న నివేదికలు: ${selectedIds.length} / 2`
                  : `Selected for comparison: ${selectedIds.length} / 2`}
              </p>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setSelectedIds([])}
                  className="inline-flex h-9 items-center gap-1 rounded-xl border border-[#E6E2D3] bg-white px-3 text-xs font-semibold text-gray-700 hover:bg-[#F8F6EE] cursor-pointer"
                >
                  <X className="h-3.5 w-3.5" />
                  <span>{language === 'te' ? 'క్లియర్' : 'Clear'}</span>
                </button>
                <button
                  type="button"
                  disabled={selectedIds.length !== 2}
                  onClick={handleOpenCompare}
                  className="inline-flex h-9 items-center gap-1.5 rounded-xl bg-[#1B4332] px-4 text-xs sm:text-sm font-semibold text-white hover:bg-[#143326] transition-colors duration-150 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <GitCompare className="h-4 w-4" />
                  <span>
                    {language === 'te'
                      ? `ఎంచుకున్న వాటిని పోల్చండి (${selectedIds.length})`
                      : `Compare Selected (${selectedIds.length})`}
                  </span>
                </button>
              </div>
            </div>
          )}

          {/* 503 DB Warning / 401 Auth Prompt Banner */}
          {error && (errorStatus === 503 || errorStatus === 401) && (
            <div
              className={`rounded-2xl border px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-sm ${
                errorStatus === 401
                  ? 'border-red-200 bg-red-50 text-red-900'
                  : 'border-[#F3DFA6] bg-[#FEF6E0] text-[#92400E]'
              }`}
            >
              <span className="font-medium">{error}</span>
              {errorStatus === 401 && (
                <Link
                  to="/login"
                  className="inline-flex h-8 items-center rounded-lg bg-[#1B4332] px-3 text-xs font-semibold text-white hover:bg-[#143326]"
                >
                  {language === 'te' ? 'లాగిన్' : 'Sign In'}
                </Link>
              )}
            </div>
          )}

          {/* Reports Content */}
          <div className="rounded-2xl border border-[#E6E2D3] bg-white/90 backdrop-blur-sm shadow-xs overflow-hidden">
            {isLoading ? (
              <div className="py-16 flex flex-col items-center justify-center gap-2 text-gray-600">
                <Loader2 className="h-7 w-7 animate-spin text-[#1B4332]" />
                <p className="text-sm">{t.reports.loading}</p>
              </div>
            ) : error && errorStatus !== 503 && errorStatus !== 401 ? (
              <div className="py-12 px-6 text-center text-sm text-red-700">{error}</div>
            ) : filteredReports.length === 0 ? (
              <div className="py-14 px-6 text-center">
                <img
                  src={cardReportsImg}
                  alt={t.reports.emptyTitle}
                  className="w-28 h-28 object-contain mx-auto mb-3"
                />
                <h2 className="text-base font-bold text-gray-900">{t.reports.emptyTitle}</h2>
                <p className="mt-1 text-sm text-gray-600">{t.reports.emptyDesc}</p>
              </div>
            ) : (
              <>
                {/* Desktop table */}
                <div className="hidden md:block overflow-x-auto">
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="bg-[#F8F6EE] border-b border-[#E6E2D3] text-xs font-semibold uppercase tracking-wide text-gray-500">
                        <th className="px-4 py-3.5 w-12" aria-label="Select" />
                        <th className="px-4 py-3.5">{t.reports.colId}</th>
                        <th className="px-4 py-3.5">{t.reports.colCrop}</th>
                        <th className="px-4 py-3.5">{t.reports.colDate}</th>
                        <th className="px-4 py-3.5">{t.reports.colIssue}</th>
                        <th className="px-4 py-3.5">{t.reports.colConfidence}</th>
                        <th className="px-4 py-3.5 text-right">{t.reports.colAction}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E6E2D3]/80 text-sm">
                      {filteredReports.map((report) => {
                        const checked = selectedIds.includes(report.id)
                        const disabled = !checked && selectedIds.length >= 2
                        return (
                          <tr
                            key={report.id}
                            className={`transition-colors ${
                              checked ? 'bg-[#ECFDF3]/60' : 'hover:bg-[#F8F6EE]/70'
                            }`}
                          >
                            <td className="px-4 py-4">
                              <input
                                type="checkbox"
                                checked={checked}
                                disabled={disabled}
                                onChange={() => toggleSelect(report.id)}
                                aria-label={`Select report ${report.id}`}
                                className="h-4 w-4 rounded border-[#C5BEA5] accent-[#1B4332] cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
                              />
                            </td>
                            <td className="px-4 py-4 font-mono text-xs font-semibold text-gray-700">
                              {report.id}
                            </td>
                            <td className="px-4 py-4 font-semibold text-gray-900">
                              {localizeCropName(report.cropName, language)}
                            </td>
                            <td className="px-4 py-4 text-gray-600 whitespace-nowrap">
                              {report.date}
                            </td>
                            <td className="px-4 py-4 text-gray-800">
                              {localizeIssueText(report.issue, language)}
                            </td>
                            <td className="px-4 py-4">
                              <ConfidenceIndicator value={report.confidence} compact />
                            </td>
                            <td className="px-4 py-4 text-right">
                              <ReportDownload report={report} />
                            </td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>

                {/* Mobile cards */}
                <div className="md:hidden divide-y divide-[#E6E2D3]">
                  {filteredReports.map((report) => {
                    const checked = selectedIds.includes(report.id)
                    const disabled = !checked && selectedIds.length >= 2
                    return (
                      <div
                        key={report.id}
                        className={`p-4 space-y-3 ${checked ? 'bg-[#ECFDF3]/60' : ''}`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex items-start gap-2.5">
                            <input
                              type="checkbox"
                              checked={checked}
                              disabled={disabled}
                              onChange={() => toggleSelect(report.id)}
                              aria-label={`Select report ${report.id}`}
                              className="mt-1 h-4 w-4 rounded border-[#C5BEA5] accent-[#1B4332] cursor-pointer disabled:opacity-40"
                            />
                            <div>
                              <p className="text-xs font-mono text-gray-500">{report.id}</p>
                              <h3 className="text-sm font-bold text-gray-900 mt-0.5">
                                {localizeCropName(report.cropName, language)}
                              </h3>
                            </div>
                          </div>
                          <ConfidenceIndicator value={report.confidence} compact />
                        </div>
                        <p className="text-sm text-gray-800">
                          {localizeIssueText(report.issue, language)}
                        </p>
                        <div className="flex items-center justify-between gap-2 pt-1">
                          <span className="text-xs text-gray-500">{report.date}</span>
                          <ReportDownload report={report} />
                        </div>
                      </div>
                    )
                  })}
                </div>
              </>
            )}
          </div>
        </>
      )}
    </div>
  )
}
