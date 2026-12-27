import { useState } from 'react'
import { Download, Loader2 } from 'lucide-react'
import { downloadReportPDF } from '../../services/reportService'
import { useLanguage } from '../../contexts/languageUtils'
import { useToast } from '../common/toastContext'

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
      ? 'bg-[#1B4332] text-white border-[#1B4332] hover:bg-[#143326]'
      : 'bg-white text-[#1B4332] border-[#E5E7E0] hover:bg-[#E9F2EC] hover:border-[#B7C9BE]'

  return (
    <button
      type="button"
      onClick={handleDownload}
      disabled={isDownloading}
      className={`inline-flex items-center justify-center gap-2 rounded-xl border px-3.5 py-2 text-xs sm:text-sm font-semibold transition-colors duration-150 cursor-pointer whitespace-nowrap disabled:opacity-60 disabled:cursor-not-allowed ${classes}`}
    >
      {isDownloading ? (
        <Loader2 className="h-4 w-4 shrink-0 animate-spin" />
      ) : (
        <Download className="h-4 w-4 shrink-0" />
      )}
      <span>{isDownloading ? t.common.generatingPdf : label || t.reports.download}</span>
    </button>
  )
}
