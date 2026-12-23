import { useState } from 'react'
import { Download, Loader2 } from 'lucide-react'
import { downloadReportPDF } from '../../services/reportService'
import { useLanguage } from '../../contexts/LanguageContext'
import { useToast } from '../common/Toast'

export default function ReportDownload({ report, label, variant = 'outline' }) {
  const { language, t } = useLanguage()
  const { showToast } = useToast()
  const [isDownloading, setIsDownloading] = useState(false)

  const handleDownload = async () => {
    if (isDownloading) return
    setIsDownloading(true)
    try {
      await downloadReportPDF(report, language)
      showToast(
        language === 'te' ? 'PDF నివేదిక డౌన్‌లోడ్ అయింది.' : 'Downloaded krishimitra_report.pdf.',
        'success'
      )
    } catch (err) {
      showToast(
        err.message || (language === 'te' ? 'నివేదిక డౌన్‌లోడ్ చేయడంలో లోపం.' : 'Failed to download PDF report.'),
        'error'
      )
    } finally {
      setIsDownloading(false)
    }
  }

  const classes =
    variant === 'primary'
      ? 'bg-[#166534] text-white border-[#166534] hover:bg-[#14532d]'
      : 'bg-white text-[#166534] border-[#E5E7EB] hover:bg-[#F0FDF4] hover:border-[#166534]/40'

  return (
    <button
      type="button"
      onClick={handleDownload}
      disabled={isDownloading}
      className={`inline-flex items-center justify-center gap-2 rounded-xl border px-3.5 py-2 text-xs sm:text-sm font-semibold transition-colors cursor-pointer whitespace-nowrap disabled:opacity-60 disabled:cursor-not-allowed ${classes}`}
    >
      {isDownloading ? (
        <Loader2 className="h-4 w-4 shrink-0 animate-spin" />
      ) : (
        <Download className="h-4 w-4 shrink-0" />
      )}
      <span>{isDownloading ? 'Generating PDF...' : label || t.reports.download}</span>
    </button>
  )
}
