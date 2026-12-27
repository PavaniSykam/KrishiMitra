import { useEffect, useMemo, useState } from 'react'
import { Loader2, Search } from 'lucide-react'
import cardReportsImg from '../assets/card-reports.png'
import {
  localizeCropName,
  localizeIssueText,
  useLanguage,
} from '../contexts/languageUtils'
import { fetchReports } from '../services/reportService'
import { CROP_OPTIONS } from '../services/diagnosisService'
import ConfidenceIndicator from '../components/diagnosis/ConfidenceIndicator'
import ReportDownload from '../components/reports/ReportDownload'

export default function Reports() {
  const { t, language } = useLanguage()
  const [reports, setReports] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [loadFailed, setLoadFailed] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [cropFilter, setCropFilter] = useState('All')

  useEffect(() => {
    let active = true
    fetchReports()
      .then((data) => {
        if (active) {
          setReports(data)
          setLoadFailed(false)
        }
      })
      .catch(() => {
        if (active) setLoadFailed(true)
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const error = loadFailed ? t.reports.loadError : ''

  const filteredReports = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    return reports.filter((report) => {
      const matchesCrop = cropFilter === 'All' || report.cropName === cropFilter
      const matchesQuery =
        !q ||
        report.cropName.toLowerCase().includes(q) ||
        report.issue.toLowerCase().includes(q) ||
        report.id.toLowerCase().includes(q)
      return matchesCrop && matchesQuery
    })
  }, [reports, searchQuery, cropFilter])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{t.reports.title}</h1>
        <p className="mt-1 text-sm text-gray-600">{t.reports.subtitle}</p>
      </div>

      {/* Filters */}
      <div className="rounded-2xl border border-[#E6E2D3] bg-white/90 backdrop-blur-sm shadow-xs p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-gray-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={t.reports.searchPlaceholder}
            className="w-full h-11 rounded-xl border border-[#E5E7EB] bg-[#F8FAF7] pl-10 pr-4 text-sm text-gray-900 placeholder:text-gray-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#166534]/30 focus:border-[#166534]"
          />
        </div>

        <select
          value={cropFilter}
          onChange={(e) => setCropFilter(e.target.value)}
          className="h-11 rounded-xl border border-[#E5E7EB] bg-white px-3.5 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-[#166534]/30 focus:border-[#166534] sm:w-48"
        >
          <option value="All">{t.reports.filterAll}</option>
          {CROP_OPTIONS.map((crop) => (
            <option key={crop.value} value={crop.value}>
              {crop.label[language] || crop.label.en}
            </option>
          ))}
        </select>
      </div>

      {/* Content */}
      <div className="rounded-2xl border border-[#E6E2D3] bg-white/90 backdrop-blur-sm shadow-xs overflow-hidden">
        {isLoading ? (
          <div className="py-16 flex flex-col items-center justify-center gap-2 text-gray-600">
            <Loader2 className="h-7 w-7 animate-spin text-[#166534]" />
            <p className="text-sm">{t.reports.loading}</p>
          </div>
        ) : error ? (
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
                    <th className="px-5 py-3.5">{t.reports.colId}</th>
                    <th className="px-5 py-3.5">{t.reports.colCrop}</th>
                    <th className="px-5 py-3.5">{t.reports.colDate}</th>
                    <th className="px-5 py-3.5">{t.reports.colIssue}</th>
                    <th className="px-5 py-3.5">{t.reports.colConfidence}</th>
                    <th className="px-5 py-3.5 text-right">{t.reports.colAction}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E6E2D3]/80 text-sm">
                  {filteredReports.map((report) => (
                    <tr key={report.id} className="hover:bg-[#F8F6EE]/70 transition-colors">
                      <td className="px-5 py-4 font-mono text-xs font-semibold text-gray-700">
                        {report.id}
                      </td>
                      <td className="px-5 py-4 font-semibold text-gray-900">
                        {localizeCropName(report.cropName, language)}
                      </td>
                      <td className="px-5 py-4 text-gray-600 whitespace-nowrap">{report.date}</td>
                      <td className="px-5 py-4 text-gray-800">
                        {localizeIssueText(report.issue, language)}
                      </td>
                      <td className="px-5 py-4">
                        <ConfidenceIndicator value={report.confidence} compact />
                      </td>
                      <td className="px-5 py-4 text-right">
                        <ReportDownload report={report} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Mobile cards */}
            <div className="md:hidden divide-y divide-[#E5E7EB]">
              {filteredReports.map((report) => (
                <div key={report.id} className="p-4 space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="text-xs font-mono text-gray-500">{report.id}</p>
                      <h3 className="text-sm font-bold text-gray-900 mt-0.5">
                        {localizeCropName(report.cropName, language)}
                      </h3>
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
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
