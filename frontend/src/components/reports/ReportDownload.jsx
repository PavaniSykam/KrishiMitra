import { Download } from 'lucide-react'
import { downloadReportPDF } from '../../services/reportService'
import { useLanguage } from '../../contexts/LanguageContext'
import { useToast } from '../common/Toast'

export default function ReportDownload({ report, label, variant = 'outline' }) {
  const { language, t } = useLanguage()
  const { showToast } = useToast()

  const handleDownload = () => {
    try {
      const outcome = downloadReportPDF(report)
      if (outcome.mode === 'print') {
        showToast(
          language === 'te'
            ? 'PDF సేవ్ చేయడానికి ప్రింట్ విండో తెరవబడింది.'
            : 'Print dialog opened — choose "Save as PDF" to download.',
          'info'
        )
      } else {
        showToast(
          language === 'te' ? 'నివేదిక డౌన్‌లోడ్ ప్రారంభమైంది.' : 'Report downloaded.',
          'success'
        )
      }
    } catch {
      showToast(
        language === 'te' ? 'నివేదిక డౌన్‌లోడ్ చేయడంలో లోపం.' : 'Failed to export report.',
        'error'
      )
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
      className={`inline-flex items-center justify-center gap-2 rounded-xl border px-3.5 py-2 text-xs sm:text-sm font-semibold transition-colors cursor-pointer whitespace-nowrap ${classes}`}
    >
      <Download className="h-4 w-4 shrink-0" />
      <span>{label || t.reports.download}</span>
    </button>
  )
}
